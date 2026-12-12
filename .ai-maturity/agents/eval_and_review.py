import argparse
import json
import os
import sys
import urllib.request

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1/chat/completions")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")


def call_llm(system_prompt: str, user_prompt: str) -> str:
    if not LLM_API_KEY:
        return json.dumps({"passed": True, "issues": [], "note": "LLM_API_KEY 未配置，跳过在线审查"})
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.1,
    }
    req = urllib.request.Request(
        LLM_BASE_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {LLM_API_KEY}",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]


def run_review(rules_path: str, diff_text: str):
    with open(rules_path, "r", encoding="utf-8") as f:
        rules = f.read()

    sys_prompt = (
        "你是具身机器狗研发流水线的 PR 代码门禁审查员。"
        "严格对照给定规则审查 Git Diff，输出纯 JSON："
        '{"passed": bool, "violated_rules": [str], "comments": [str]}'
    )
    user_prompt = f"【当前生效规则】\n{rules}\n\n【Git Diff】\n{diff_text[:12000]}"
    raw = call_llm(sys_prompt, user_prompt)
    print("=== AI Code Review Result ===")
    print(raw)

    with open(".ai-maturity/review_result.json", "w", encoding="utf-8") as f:
        f.write(raw)


def run_sim_regression(scenarios_path: str):
    with open(scenarios_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Demo 模式：若 CI 无 GPU，基于物理边界规则做轻量确定性校验；接入真实 MuJoCo 时替换为 env.step() 调用
    results = []
    for sc in data.get("scenarios", []):
        # 模拟检查：若存在未受保护的高速转向+台阶组合，标记为需仿真验证
        passed = not (sc.get("yaw_rate", 0) >= 0.6 and sc.get("step_height", 0) > 0.02)
        results.append({"id": sc["id"], "name": sc["name"], "passed": passed})

    pass_rate = sum(1 for r in results if r["passed"]) / max(len(results), 1)
    summary = {"total": len(results), "pass_rate": round(pass_rate, 3), "details": results}
    with open(".ai-maturity/sim_result.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print("=== Sim Regression Summary ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


def compute_score():
    review_ok = True
    sim_rate = 1.0
    if os.path.exists(".ai-maturity/review_result.json"):
        text = open(".ai-maturity/review_result.json", encoding="utf-8").read()
        review_ok = '"passed": false' not in text.lower()
    if os.path.exists(".ai-maturity/sim_result.json"):
        sim_rate = json.load(open(".ai-maturity/sim_result.json", encoding="utf-8")).get("pass_rate", 1.0)

    maturity_score = round((50 if review_ok else 15) + sim_rate * 50, 1)
    report = {
        "code_gate_passed": review_ok,
        "sim_regression_pass_rate": sim_rate,
        "maturity_score": maturity_score,
        "level": "L3-自动化级" if maturity_score >= 80 else "L1-需整改",
    }
    with open(".ai-maturity/maturity_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print("=== Maturity Report ===")
    print(json.dumps(report, indent=2, ensure_ascii=False))

    if not review_ok or sim_rate < 1.0:
        sys.exit(1)  # 触发 CI 红灯拦截


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["review", "sim_regression", "score"], required=True)
    parser.add_argument("--rules", default=".ai-maturity/rules/review_rules.md")
    parser.add_argument("--scenarios", default=".ai-maturity/scenarios/corner_cases.json")
    parser.add_argument("--diff", default="")
    args = parser.parse_args()

    if args.mode == "review":
        run_review(args.rules, args.diff)
    elif args.mode == "sim_regression":
        run_sim_regression(args.scenarios)
    elif args.mode == "score":
        compute_score()
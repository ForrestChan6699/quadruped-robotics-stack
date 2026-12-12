import argparse
import json
import os
import re
import urllib.request

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1/chat/completions")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")


def call_llm(system_prompt: str, user_prompt: str) -> dict:
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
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
        content = json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]
    # 提取 JSON 块
    match = re.search(r"\{.*\}", content, re.S)
    return json.loads(match.group(0) if match else content)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--issue-body", required=True)
    parser.add_argument("--current-rules", required=True)
    parser.add_argument("--current-scenarios", required=True)
    args = parser.parse_args()

    rules_text = open(args.current_rules, encoding="utf-8").read()
    scenarios_data = json.load(open(args.current_scenarios, encoding="utf-8"))

    sys_prompt = """你是具身机器狗研发体系的 RSI 元优化引擎。
根据逃逸故障报告，生成 1 条新的具体 PR 审查规则和 1 个新的仿真回归工况。
红线：严禁放宽任何物理安全阈值（如最大力矩、倾角限制）。
严格输出纯 JSON：
{
  "root_cause": "漏检原因简述",
  "new_review_rule": "单行具体的审查规则（含关注的参数或模块名）",
  "new_sim_scenario": {
    "id": "SC-AUTO-XXX",
    "name": "snake_case_name",
    "terrain": "stairs_or_slope_or_flat",
    "vx": 0.4,
    "yaw_rate": 0.8,
    "step_height": 0.03,
    "max_allowed_tilt_deg": 25.0
  }
}"""

    user_prompt = (
        f"【逃逸故障报告】\n{args.issue_body}\n\n"
        f"【当前规则】\n{rules_text}\n\n"
        f"【当前仿真用例】\n{json.dumps(scenarios_data, ensure_ascii=False)}"
    )

    patch = call_llm(sys_prompt, user_prompt)
    print("=== RSI Patch Generated ===")
    print(json.dumps(patch, indent=2, ensure_ascii=False))

    # 1. 追加新规则到 review_rules.md
    with open(args.current_rules, "a", encoding="utf-8") as f:
        f.write(f"\n- [AI-RSI Evolved] {patch['new_review_rule']} (根因: {patch['root_cause']})\n")

    # 2. 追加新工况到 corner_cases.json
    new_sc = patch["new_sim_scenario"]
    new_sc["id"] = f"SC-{len(scenarios_data['scenarios']) + 1:03d}"
    scenarios_data["scenarios"].append(new_sc)
    with open(args.current_scenarios, "w", encoding="utf-8") as f:
        json.dump(scenarios_data, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
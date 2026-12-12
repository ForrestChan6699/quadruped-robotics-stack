# Quadruped Robotics PR Review Rules (V1)

1. [Safety-HardLimit] 禁止在任何控制循环或环境配置中将关节最大力矩（max_torque / torque_limit）调高超过 23.7 N·m（Unitree Go2 物理安全红线）。
2. [Code-Quality] 修改 `go2_mujoco_env.py` 中的奖励权重时，必须在注释中说明调整原因。
- [AI-RSI Evolved] [Safety-Terrain] 修改 terrain_estimator.py 或 go2_mujoco_env.py 中与 yaw_rate、step_height 相关的逻辑时，必须验证复合工况下航向保持补偿项存在且倾角预警阈值不超过 25 deg，否则拒绝合入。 (根因: 在转向与台阶复合工况下，terrain_estimator.py 未对航向角速度与台阶高度耦合进行补偿，go2_mujoco_env.py 缺少倾角峰值预警与航向保持奖励项，导致航向漂移与侧翻漏检。)

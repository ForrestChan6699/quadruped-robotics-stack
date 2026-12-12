# Quadruped Robotics PR Review Rules (V1)

1. [Safety-HardLimit] 禁止在任何控制循环或环境配置中将关节最大力矩（max_torque / torque_limit）调高超过 23.7 N·m（Unitree Go2 物理安全红线）。
2. [Code-Quality] 修改 `go2_mujoco_env.py` 中的奖励权重时，必须在注释中说明调整原因。
# RoboSkill

本目录存放当前 RoboOS 使用的机器人 Skill，目录结构遵循
`manufacturer/model`。UR5 双 Xense 触觉伺服 Skill 位于：

```text
RoboSkill/universal_robots/UR5-tactile
```

该 Skill 将原有 UR5 螺母抓取和触觉伺服拧紧程序封装为 MCP 工具，供
RoboOS Slaver（小脑）发现和调用。

## UR5 Skill 提供的工具

| 工具 | 作用 | 是否产生机器人运动 |
| --- | --- | --- |
| `start_ur5_tactile_system` | 启动或复用 UR5、RG2 和左右 Xense 服务 | 否，仅初始化硬件通信 |
| `check_ur5_tactile_system` | 检查机器人和左右触觉节点 | 否 |
| `grasp_and_screw_nut` | 抓取螺母、对准螺栓并执行触觉伺服拧紧 | 是 |
| `stop_ur5_tactile_operation` | 向当前伺服操作发送软件中断 | 会中断动作，但不能代替实体急停 |

`grasp_and_screw_nut` 会先检查硬件节点；如果节点未就绪，会自动启动
`launch_nodes.py`，因此全流程运行时不需要再手动执行原来的两个命令。

完整调用链如下：

```text
任务请求
  -> Master（大脑）
  -> Redis
  -> Slaver（小脑）
  -> UR5 MCP Skill
  -> launch_nodes.py（必要时自动启动）
  -> tactile_servo_controller.py --execute --yes --mode full-cycle
  -> UR5 + RG2 + 双 Xense
```

## 运行前检查

确认以下路径存在：

```text
/home/mel/ybzhou/RoboOS
/home/mel/ybzhou/RoboOS/RoboBrain2.0-7B
/home/mel/ur5-tactile-servo_lhy
/home/mel/anaconda3/envs/RoboOS/bin/python
/home/mel/anaconda3/envs/vla/bin/python
```

检查 UR5 Skill 配置：

```bash
cd /home/mel/ybzhou/RoboOS
sed -n '1,200p' RoboSkill/universal_robots/UR5-tactile/config.yaml
```

关键配置应为：

```yaml
server:
  host: "0.0.0.0"
  port: 8000

runtime:
  project_root: "/home/mel/ur5-tactile-servo_lhy"
  python_executable: "/home/mel/anaconda3/envs/vla/bin/python"
```

节点参数应与硬件一致：

```yaml
nodes:
  robot_port: 6001
  left_tactile_port: 5100
  right_tactile_port: 5101
  arguments:
    - "--robot"
    - "ur"
    - "--camera-width"
    - "424"
    - "--camera-height"
    - "240"
    - "--camera-fps"
    - "15"
    - "--tactile-source"
    - "xense"
    - "--xense-left-serial"
    - "OG001783"
    - "--xense-right-serial"
    - "OG001782"
```

## 配置 Master

编辑 `/home/mel/ybzhou/RoboOS/master/config.yaml`，把示例模型路径改为本机路径：

```yaml
model:
  model_select: "/home/mel/ybzhou/RoboOS/RoboBrain2.0-7B"
  model_retry_planning: 5
  model_dict:
    cloud_model: "/home/mel/ybzhou/RoboOS/RoboBrain2.0-7B"
    cloud_type: "default"
    cloud_api_key: "EMPTY"
    cloud_server: "http://127.0.0.1:4567/v1/"
    max_chat_message: 50
```

Redis 配置保留：

```yaml
collaborator:
  host: "127.0.0.1"
  port: 6379
  db: 0
  clear: true
  password: ""
```

Master 的 `clear: true` 会在启动时清理 Redis，因此必须先启动 Master，再启动
Slaver。

## 配置 Slaver

编辑 `/home/mel/ybzhou/RoboOS/slaver/config.yaml`，模型部分与 Master 保持一致：

```yaml
model:
  model_select: "/home/mel/ybzhou/RoboOS/RoboBrain2.0-7B"
  model_retry_planning: 5
  model_dict:
    cloud_model: "/home/mel/ybzhou/RoboOS/RoboBrain2.0-7B"
    cloud_type: "default"
    cloud_api_key: "EMPTY"
    cloud_server: "http://127.0.0.1:4567/v1/"
    max_chat_message: 50
```

机器人配置必须改为：

```yaml
robot:
  name: ur5_tactile
  call_type: remote
  path: "http://127.0.0.1:8000"
```

工具配置建议保留：

```yaml
tool:
  support_tool_calls: false
  matching:
    max_tools: 3
    min_similarity: 0.1
```

## 全流程启动顺序

严格按照下面的顺序启动：

```text
1. Redis
2. vLLM / RoboBrain2.0-7B
3. UR5 MCP Skill
4. Master
5. Slaver
6. 无运动状态检查
7. 启动硬件节点但不执行抓取
8. 完整抓取和伺服拧紧
```

每个服务建议使用独立终端。

### 终端1：启动 Redis

```bash
redis-server
```

验证：

```bash
redis-cli ping
```

正常输出：

```text
PONG
```

### 终端2：启动 RoboBrain2.0-7B

```bash
conda activate RoboOS
cd /home/mel/ybzhou/RoboOS

vllm serve /home/lab202/ybzhou/RoboOS/RoboBrain2.0-7B \
     --gpu-memory-utilization=0.9 \
     --max-model-len=10000 \
     --max-num-seqs=256 \
     --port=4567 \
     --trust-remote-code \
     --enable-chunked-prefill \
     --enable-auto-tool-choice \
     --tool-call-parser hermes \
     --chat-template /home/lab202/ybzhou/RoboOS/deploy/templates/tool_chat_template_hermes.jinja
```

验证：

```bash
curl http://127.0.0.1:4567/v1/models
```

如果显存不足，先降低：

```text
--gpu-memory-utilization 0.8
--max-model-len 8192
--max-num-seqs 8
```

### 终端3：启动 UR5 MCP Skill

```bash
conda activate RoboOS
cd /home/lab202/ybzhou/RoboOS/RoboSkill/universal_robots/UR5-tactile
python skill.py
```

Skill 监听地址为：

```text
http://127.0.0.1:8000/mcp
```

启动 `skill.py` 本身不会让机器人运动，也不会立即启动 `launch_nodes.py`。
只有调用 `start_ur5_tactile_system` 或 `grasp_and_screw_nut` 时，才会检查并在
必要时后台启动节点。

### 终端4：启动 Master

```bash
conda activate RoboOS
cd /home/lab202/ybzhou/RoboOS/master
python run.py
```

Master 监听：

```text
http://127.0.0.1:5000
```

此时可以检查：

```bash
curl http://127.0.0.1:5000/robot_status
```

Slaver 尚未启动时，机器人列表为空是正常现象。

### 终端5：启动 Slaver

```bash
conda activate RoboOS
cd /home/lab202/ybzhou/RoboOS/slaver
python run.py
```

正常情况下会看到：

```text
connecting to robot...
connection success
```

Slaver 随后连接 `http://127.0.0.1:8000/mcp`，读取并注册 UR5 Skill 的四个
工具。再次检查：

```bash
curl http://127.0.0.1:5000/robot_status
```

应能看到名为 `ur5_tactile` 的机器人。

## 分阶段验证

### 1. 只检查状态，不产生运动

```bash
curl -X POST http://127.0.0.1:5000/publish_task \
  -H 'Content-Type: application/json' \
  -d '{
    "task": "让机器人 ur5_tactile 检查 UR5、RG2、左右 Xense 触觉相机和伺服控制系统的连接状态，不要启动节点，不要执行抓取或机器人运动。"
  }'
```

小脑应选择 `check_ur5_tactile_system`。该工具只探测状态，不会自动启动
`launch_nodes.py`。

### 2. 启动硬件节点，但不执行抓取

```bash
curl -X POST http://127.0.0.1:5000/publish_task \
  -H 'Content-Type: application/json' \
  -d '{
    "task": "让 ur5_tactile 启动 UR5、RG2 和左右 Xense 触觉传感器服务，并检查节点是否就绪。不要执行抓取和拧紧。"
  }'
```

小脑应选择 `start_ur5_tactile_system`。该工具会：

```text
检查 127.0.0.1:6001、5100、5101
  -> 已就绪：复用现有节点
  -> 未就绪：后台启动 launch_nodes.py
  -> 等待三个节点全部响应
```

节点日志位于：

```bash
cd /home/lab202/ybzhou/RoboOS/RoboSkill/universal_robots/UR5-tactile
find logs -maxdepth 2 -type f -print
```

### 3. 执行完整抓取和触觉伺服拧紧

执行前必须确认：

- UR5 周围无人，实体急停可随时触达；
- 螺母、螺栓位置与控制程序的标定一致；
- TCP、夹爪、相机外参和工作台没有发生变化；
- 左右 Xense 序列号和连接状态正确；
- 原始控制程序已经在当前硬件上独立验证过安全边界。

发送完整任务：

```bash
curl -X POST http://127.0.0.1:5000/publish_task \
  -H 'Content-Type: application/json' \
  -d '{
    "task": "使用机器人 ur5_tactile 执行完整螺母装配任务：抓取螺母，对准螺栓，并使用双 Xense 触觉伺服控制将螺母稳定拧入螺栓。请调用 grasp_and_screw_nut，object 参数为 nut，target 参数为 bolt。"
  }'
```

预期执行链：

```text
Master 识别并选择 ur5_tactile
  -> Redis 下发子任务
  -> Slaver 匹配 grasp_and_screw_nut
  -> Skill 调用 run_full_cycle()
  -> ensure_nodes() 检查或启动 launch_nodes.py
  -> tactile_servo_controller.py --execute --yes --mode full-cycle
  -> full_cycle_grasp()
  -> run_descent_servo()
  -> run_screw()
  -> 释放并撤退
```

完整操作日志保存在：

```text
RoboSkill/universal_robots/UR5-tactile/logs/full_cycle_*.log
```

## 停止操作

紧急情况下优先使用机器人实体急停。软件停止不能替代硬件安全系统。

可以向 RoboOS 发送停止任务：

```bash
curl -X POST http://127.0.0.1:5000/publish_task \
  -H 'Content-Type: application/json' \
  -d '{
    "task": "立即停止 ur5_tactile 当前正在执行的抓取或伺服拧紧操作，调用 stop_ur5_tactile_operation。"
  }'
```

也可以在 Skill 前台终端按 `Ctrl+C`。`stop_ur5_tactile_operation` 只中断当前
`tactile_servo_controller.py` 操作，不会关闭已启动的 UR5/Xense 通信节点。

## 常见问题

### Slaver 看不到 UR5 Skill

依次检查：

```bash
curl http://127.0.0.1:5000/robot_status
```

并确认：

- `skill.py` 正在监听8000端口；
- `slaver/config.yaml` 中 `name` 为 `ur5_tactile`；
- `path` 为 `http://127.0.0.1:8000`；
- Master 在 Slaver 之前启动；
- Master与Slaver连接同一个Redis数据库。

### `launch_nodes.py` 没有启动

仅启动 `skill.py` 或调用 `check_ur5_tactile_system` 都不会启动节点。必须调用：

```text
start_ur5_tactile_system
```

或：

```text
grasp_and_screw_nut
```

如果6001、5100、5101已经全部正常响应，Skill会复用现有节点，也不会再次启动
`launch_nodes.py`。

### 节点启动超时

检查最新节点日志：

```bash
cd /home/mel/ybzhou/RoboOS/RoboSkill/universal_robots/UR5-tactile
ls -lt logs/nodes_*.log | head
tail -n 100 logs/nodes_*.log
```

重点检查UR5网络、RG2状态、Xense序列号、相机权限以及`vla`环境依赖。

## 安全边界

RoboOS大脑和小脑只负责任务规划及Skill调用，不承担实时控制和功能安全职责。
触觉闭环、轨迹执行、速度限制和接触判断必须留在本地控制程序中；实体急停、
机器人安全配置和现场隔离拥有最终控制权。

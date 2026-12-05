<div align="center">
  <img src="./assets/logo2.png" width="200" alt="RoboOS 标志" />
</div>

# RoboOS

面向跨本体与多智能体协作的分层具身智能框架。

<p align="center">
  ⭐️ <a href="">项目主页（即将推出）</a> │ 🌎 <a href="">演示（即将推出）</a> │ 📑 <a href="https://arxiv.org/abs/2505.03673">技术报告</a>
</p>

<p align="center">
  🤖 <a href="https://github.com/FlagOpen/RoboBrain2.0/">RoboBrain 2.0</a> 是 RoboBrain 的升级版，提升了感知、推理和执行能力。
</p>

<p align="center">
  🤖 <a href="https://github.com/FlagOpen/RoboBrain/">RoboBrain 1.0</a> 是面向机器人操作的统一大脑模型，覆盖从抽象规划到具体操作的任务。
</p>

💬 如有问题，欢迎通过微信联系我们。

<p align="center">
  <img src="./assets/wechat.png" width="300" alt="微信二维码" />
</p>

## 🔥 项目概览

工业自动化、服务机器人和智能制造等场景对多智能体协作提出了更高要求。现有机器人系统仍面临跨本体适配困难、任务调度效率低和动态纠错能力不足等问题。OpenVLA、RDT、Pi-0 等端到端视觉语言动作（VLA）模型在长时序规划和任务泛化方面仍有限，Helix、Gemini-Robotics、GR00T-N1 等分层 VLA 模型在跨本体兼容和多智能体协调方面也有局限。

RoboOS 是首个基于**大脑—小脑分层架构**的开源具身操作系统，旨在将机器人从单智能体任务扩展到多智能体协作。系统由三个组件组成。

1. **具身云端模型**采用多模态大语言模型（MLLM），负责全局感知和高层决策。
2. **小脑技能库**以模块化、即插即用的方式组织机器人技能，支持执行多个技能。
3. **实时共享记忆**同步各智能体在不同时间和空间中的状态，供协作时使用。

RoboOS 通过分层信息流连接具身大脑与小脑技能库，支持长时序任务的规划、调度和纠错，并借助实时共享记忆协调多个智能体。系统还优化了端云通信和云端分布式推理，以支持高频交互和规模化部署。

在餐厅、家庭和超市等真实场景中，RoboOS 已用于单臂、双臂、人形和轮式机器人，验证了框架对不同本体和任务场景的适用性。

### RoboOS 2.0 架构（SaaS + MCP）

<div align="center">
  <img src="./assets/overview2.png" width="600" alt="RoboOS 2.0 架构" />
</div>

## <a id="RoadMap">🎯 路线图</a>

- [x] 发布 **RoboOS 1.0**
- [x] 发布 RoboOS [技术报告](https://arxiv.org/abs/2505.03673)
- [x] 发布 **RoboOS 2.0 独立部署版**
- [ ] 发布详细的**用户手册**
- [ ] 发布更多基于 RoboOS 的**多智能体协作演示**

## <a id="Manual">⭐️ 使用指南</a>

### 1. 环境要求

- Python 3.10 或更新版本
- Redis 服务
- pip 包管理器

### 🎥 部署视频教程

建议开始前观看[部署视频教程](https://flagopen.github.io/RoboOS/assets/Deployment.mp4)。

### 🚀 2. 部署方式

可按使用场景选择 Docker 部署或源码部署。

#### 🐳 2.1 Docker 部署（推荐）

适合快速搭建和生产环境。

##### 2.1.1 拉取 Docker 镜像

```bash
docker pull flagrelease-registry.cn-beijing.cr.aliyuncs.com/flagrelease/flagrelease:flagscale_agent_RoboOS_v2.0
```

##### 2.1.2 启动容器

```bash
# 可按需将本地 RoboBrain 模型挂载到容器中。

docker run -itd \
    --gpus all \
    --shm-size=500g \
    --name agent \
    --hostname flagscale-agent \
    -v {your_local_path}/BAAI/RoboBrain2.0-7B:/workspace/RoboBrain2.0-7B \
    --network=host \
    -p 8888:8888 \
    -w /workspace/RoboOS \
    flagrelease-registry.cn-beijing.cr.aliyuncs.com/flagrelease/flagrelease:flagscale_agent_RoboOS_v2.0
```

##### 2.1.3 打开部署页面

```text
http://127.0.0.1:8888
```

#### 2.2 从源码部署

适合本地开发、调试和扩展功能。

##### 2.2.1 克隆仓库

```bash
git clone -b stand-alone https://github.com/FlagOpen/RoboOS.git
cd RoboOS
```

##### 2.2.2 安装依赖

```bash
# 建议在虚拟环境中安装。
pip install -r requirements.txt

# 从 GitHub 克隆 FlagScale，并切换到指定提交。
git clone https://github.com/FlagOpen/FlagScale
cd FlagScale
git checkout 3fc2037f90917227bd4aebabd9d7b330523f437c

# 设置 PYTHONPATH 后安装 FlagScale。
PYTHONPATH=./:$PYTHONPATH pip install . --verbose --no-build-isolation
```

##### 2.2.3 启动部署服务

回到 RoboOS 仓库根目录后，运行以下命令。

```bash
cd deploy

python run.py
```

##### 2.2.4 打开部署页面

```text
http://127.0.0.1:8888
```

### ⚙️ 3. 配置技能库

RoboOS 支持本地和远程两种机器人技能接入方式。Realman RMC-LA 的环境配置、示例技能和接入步骤见 [Realman RMC-LA 技能文档](https://github.com/FlagOpen/RoboSkill/blob/main/realman/RMC-LA/README.md)。

#### ✅ 本地模式

1. 克隆 RoboSkill 仓库。

   ```bash
   git clone https://github.com/FlagOpen/RoboSkill
   ```

2. 将 `skill.py` 放到部署网页指定的路径，例如 `slaver/demo_robot_local/skill.py`。

#### 🌐 远程模式

1. 将 `skill.py` 放到可通过网络访问的服务器上，例如机器人端。
2. 在该服务器上启动技能服务。

   ```bash
   python skill.py
   ```

### ✅ 4. 完成网页配置

在浏览器访问 `http://127.0.0.1:8888`，按页面提示完成配置。配置完成后，即可通过网页向机器人发送任务并触发技能。

### ⚡️ 5. 启动 vLLM 模型服务

RoboOS 需要大语言模型后端完成推理和工具调用。推荐用 **vLLM** 提供 [RoboBrain2.0-7B](https://www.modelscope.cn/models/BAAI/RoboBrain2.0-7B/summary) 模型服务。

#### 5.1 安装 vLLM

```bash
pip install vllm
```

#### 5.2 准备聊天模板

工具调用解析需要 `tool_chat_template_hermes.jinja`。请确认模板位于以下路径。

```text
RoboOS/deploy/templates/tool_chat_template_hermes.jinja
```

#### 5.3 启动 vLLM

运行以下命令启动模型服务。

```bash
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

### ⚙️ 6. 配置 Master 和 Slaver

运行前需要分别配置 **Master** 和 **Slaver**。两者各用一份 `config.yaml`，用于设置模型连接、音频和日志等选项。

#### 6.1 配置文件

- `master/config.yaml`
- `slaver/config.yaml`

下面是示例配置，可按实际运行环境调整。

```yaml
# 云端模型服务（vLLM）
model:
  model_select: "/workspace/model/BAAI/RoboBrain2.0-7B"
  model_retry_planning: 5
  model_dict:
    cloud_model: "/workspace/model/BAAI/RoboBrain2.0-7B"
    cloud_type: "default"
    cloud_api_key: "EMPTY"
    cloud_server: "http://localhost:4567/v1/"
    max_chat_message: 50

# 基于 Redis 的协作模块
collaborator:
  host: "127.0.0.1"
  port: 6379
  db: 0
  clear: true
  password: ""

# Slaver 的机器人配置
robot:
  # local 模式使用目录名，例如 demo_robot。
  # remote 模式填写服务地址，例如 http://127.0.0.1:8000，并在机器人端运行 skill.py。
  # call_type: local
  # path: "demo_robot_local"
  name: demo_robot
  call_type: remote
  path: "http://127.0.0.1:8000"

# Master 的场景描述
profile:
  path: ./scene/profile.yaml

# Slaver 的工具配置
tool:
  # 模型是否针对工具调用进行了训练。
  support_tool_calls: false
```

#### 6.2 主要参数

- `model.model_dict.cloud_server` 指向 vLLM 模型服务，示例地址为 `http://localhost:4567/v1/`。
- `collaborator` 配置 Redis 连接，示例地址为 `127.0.0.1:6379`。
- `profile` 指定描述任务环境的场景 YAML 文件，例如 `./scene/profile.yaml`。
- `tool` 配置模型的工具调用能力。模型经过工具调用训练时，可设置 `support_tool_calls: true`。
- `robot` 配置机器人名称及本地或远程技能接入方式。

⚠️ 启动前请检查上述配置，确保能连接 vLLM 和 Redis，并加载场景和工具配置。

## 🔧 手动部署（进阶）

也可以从源码分别启动各组件。下面的启动命令分别在 RoboOS 仓库根目录执行。

### 1️⃣ 启动 Master

**Master** 接收任务，将任务拆成子任务，再分派给可用的 Slaver。

```bash
cd master

python run.py
```

> ⚠️ 请先启动 Master，供 Slaver 启动后注册。

### 2️⃣ 启动 Slaver

**Slaver** 连接 Master，并在机器人上执行分派的子任务。

```bash
cd slaver
python run.py
```

可以在不同机器人或终端中启动多个 Slaver，让它们连接到同一个 Master。

### 📤 手动发布任务

启动 **Master** 和 **Slaver** 后，可以用下面两种方式发布任务。

#### ✅ 方式一：用 Python 发送 HTTP 请求

```python
import requests

# 将地址改成 Master 的实际 IP 或主机名。
MASTER_URL = "http://localhost:5000/publish_task"

payload = {
    "task": "你现在在厨房桌旁。拿起厨房桌上的苹果，前往餐桌并放下苹果，再从餐桌上拿起碗，回到厨房桌旁并放下碗。"
}

response = requests.post(MASTER_URL, json=payload)

print("Status:", response.status_code)
print("Response:", response.json())
```

> 请确认 Master 已启动，且可以访问其 5000 端口。

#### ✅ 方式二：用网页发布任务

从 RoboOS 仓库根目录启动部署服务，再打开任务发布页面。

```bash
cd deploy
python run.py

# 然后访问 http://127.0.0.1:8888/release
```

## ✨ 操作演示

### 网页部署与配置

启动容器或部署脚本后，在浏览器打开部署页面。

```text
http://127.0.0.1:8888
```

<div align="center">
  <img src="./assets/deploy_0.png" alt="RoboOS 部署首页" />
</div>

点击 **Start Deployment** 进入配置流程。

<div align="center">
  <img src="./assets/deploy_1.png" alt="开始部署后的配置页面" />
</div>

#### 基础设置

1. **Conda 环境选择**。选择运行 RoboOS 的 Conda 环境。
2. **🧠 推理服务配置（Inference Service Configuration）**。勾选后，容器内会自动启动内置推理服务。保持未勾选时，可以连接已部署的外部推理服务，例如远程服务器上的 RoboBrain。

#### 高级设置

部署前可检查并调整以下配置。

1. **Master 配置**

   <div align="center">
     <img src="./assets/deploy_master_0.png" alt="Master 配置界面" />
   </div>

2. **Slaver 配置**

   <div align="center">
     <img src="./assets/deploy_slaver_0.png" alt="Slaver 配置界面" />
   </div>

3. **机器人工具配置**

   此处可预览机器人已注册的技能。查看前请先启动技能服务。

   <div align="center">
     <img src="./assets/deploy_slaver_tools_0.png" alt="机器人工具配置界面" />
   </div>

4. **启动部署**

   配置完成后，点击 **Start Deployment** 启动系统。

   <div align="center">
     <img src="./assets/deploy_2.png" alt="启动 RoboOS 部署" />
   </div>

### 🚀 发布和执行任务

#### 📝 第一步：点击发布任务

点击 **Publish Task** 按钮。

<div align="center">
  <img src="./assets/publish_task_0.png" alt="任务发布界面" />
</div>

#### 📤 第二步：输入自然语言指令

```text
你现在在厨房桌旁。拿起厨房桌上的苹果，前往餐桌并放下苹果，再从餐桌上拿起碗，回到厨房桌旁并放下碗。
```

#### ⚙️ 第三步：查看任务拆分和执行结果

Master 自动将任务拆分为子任务，并分派给可用的 Slaver。

<div align="center">
  <img src="./assets/master_subtask.png" alt="Master 拆分子任务的结果" />
</div>

## <a id="Citation">📑 引用</a>

如在研究中使用本项目，欢迎引用以下论文。

```bib
@article{tan2025roboos,
  title={RoboOS: A Hierarchical Embodied Framework for Cross-Embodiment and Multi-Agent Collaboration},
  author={Tan, Huajie and Hao, Xiaoshuai and Lin, Minglan and Wang, Pengwei and Lyu, Yaoxu and Cao, Mingyu and Wang, Zhongyuan and Zhang, Shanghang},
  journal={arXiv preprint arXiv:2505.03673},
  year={2025}
}

@article{ji2025robobrain,
  title={RoboBrain: A Unified Brain Model for Robotic Manipulation from Abstract to Concrete},
  author={Ji, Yuheng and Tan, Huajie and Shi, Jiayu and Hao, Xiaoshuai and Zhang, Yuan and Zhang, Hengyuan and Wang, Pengwei and Zhao, Mengdi and Mu, Yao and An, Pengju and others},
  journal={arXiv preprint arXiv:2502.21257},
  year={2025}
}
```

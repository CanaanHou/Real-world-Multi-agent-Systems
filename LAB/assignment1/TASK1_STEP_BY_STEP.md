# Task 1 实机操作手册｜从创建 Docker 到三房间搜索

使用独立项目 **`LAB/assignment1`**。以下以 2026-12-14 跑通单房间测试的 **`tb_111`、ROS 域 `78`** 为例。实验目标是从指定起点出发，在房间 1、2、3 的入口依次停车读牌，读完三块牌后再进入目标水果所在的房间停车。

| Step | 操作 | 目的 |
|---|---|---|
| 1 | [Create a Docker](#docker) | 创建或进入电脑端容器，确认项目和编译结果 |
| 2 | [确认 IP 并 SSH 登录](#ssh) | 从笔记本进入分配给你的树莓派 |
| 3 | [检查车端配置](#robot-env) | 确认车名、通信域、相机和驱动状态 |
| 4 | [Bring up Humble](#bringup) | 让树莓派启动传感器、底盘驱动和车端 Zenoh |
| 5 | [配置电脑端环境](#profile) | 为这辆车建立独立的实机配置 |
| 6 | [连接 Zenoh](#zenoh) | 验证电脑本地监听和到机器人的 TCP 连接 |
| 7 | [检查 ROS 2 Topics](#topics) | 确认电脑可以发现正确机器人的话题 |
| 8 | [Hardware Check](#hardware) | 确认收到实时数据，并检查是否有重复的服务 |
| 9 | [Localisation 和 RViz](#localise) | 加载实际地图，设置并验证机器人位姿 |
| 10 | [Camera 和 ArUco](#camera) | 验证相机画面、标记 ID 和水果标签 |
| 11 | [测量七个位姿](#survey) | 记录起点、三个观察点及三个停车点 |
| 12 | [启动 Nav2](#nav) | 从手动控制切换到自主导航 |
| 13 | [单房间测试与完整任务](#mission) | 验证第一段导航，再完成三房间搜索 |
| 14 | [导出结果、复跑与收尾](#report) | 保存证据，确认下一轮从同一起点开始 |

**第一次用**，从第 1 步开始。**同一辆车再次连接**，先进入已有容器，核对第 3、4 步，再检查第 6 步的端口。**上次出现 Error 137 或车上的目录消失**，先看[车端故障](#robot-error)。**只想再跑一轮**，看[复跑步骤](#repeat)。

<a id="docker"></a>

## Step 1 · Create a Docker｜创建或进入电脑端容器

### 1.1 在笔记本创建工作环境

在 **Ubuntu 宿主机** 新开终端，提示符应以 `canaan@...` 开头。先进入项目目录，再执行启动脚本。后面每次说“新开一个容器终端”，都在笔记本新窗口执行这两行。

```bash
cd "$HOME/桌面/Real-world-Multi-agent-Systems/LAB/assignment1"
./docker.sh
```

看到 `root@...:/work/assignment1#` 就已经进入电脑容器。执行以下两行核对挂载和依赖。

```bash
pwd
ls Makefile maps/my_arena.yaml maps/my_arena.pgm
```

**为什么先做这个？** 电脑负责 RViz、定位、规划、任务和日志。树莓派负责采集传感器数据和运行底盘驱动。先准备电脑环境，可以在占用实车之前发现缺少的依赖。两端的启动顺序可以调整，连接测试需要两端都已就绪。此时还没有登录机器人。

[启动脚本](docker.sh) 根据容器状态自动处理以下操作。

| 电脑端设置 | 脚本做了什么 | 对实验的影响 |
|---|---|---|
| `comp0182-assignment1` | 首次创建，已停止则启动，运行中直接进入 | 多个终端共用一个容器，不必重复 `docker run` |
| `comp0182-task1` | 首次创建时读取已有课程容器的镜像 ID 和 X11 授权路径 | 若旧容器不存在，先按本机课程环境恢复它。此脚本无法在空白电脑独立安装所有依赖 |
| `--network host` | 与 Linux 宿主机共享网络 | 容器能访问本机路由 `127.0.0.1:17448`，对外用笔记本的局域网 IP |
| 项目目录绑定到 `/work/assignment1` | 直接挂载这份源代码 | VS Code 的改动、地图、采点文件和日志都能在两边看到 |
| `comp0182-assignment1-ws` | 单独挂载到 `/work/assignment1/ros2_ws` | 编译结果保存在 Docker 卷里，要在容器内检查 |
| `DISPLAY`、X11 和 Xauthority | 让容器访问当前桌面显示服务 | RViz 可以在笔记本上开窗 |

### 1.2 首次使用或启动失败时检查 Docker

以下是**宿主机**上的排查命令，已经进入容器就另开一个 Ubuntu 终端。若 Docker 提示权限不足，可在宿主机对相应命令加 `sudo`，例如 `sudo ./docker.sh`。

```bash
docker ps -a
docker inspect -f '{{.HostConfig.NetworkMode}}' comp0182-assignment1
docker inspect -f '{{range .Mounts}}{{println .Source "->" .Destination}}{{end}}' comp0182-assignment1
```

`docker ps -a` 同时列出运行中和已停止的容器。创建成功后应能看到容器名、网络模式 `host` 以及上述两个工作目录挂载。首次创建失败时检查 `docker inspect comp0182-task1` 和 `echo "$DISPLAY"`。

如果容器已经存在，也可以不用脚本，手动进入。仅在状态为 `Exited` 时执行第一行，状态为 `Up` 时只执行第二行。

```bash
sudo docker start comp0182-assignment1
sudo docker exec -it -w /work/assignment1 comp0182-assignment1 bash
```

`start` 启动现有容器，`exec` 在其内部打开新的 Bash。单独执行 `docker run ... bash` 会把 `bash` 当成镜像名，无法复用这个环境。

### 1.3 是否要重新 build？

在 **电脑容器** 检查已有安装。

```bash
ls ros2_ws/install/setup.bash /opt/mas-zenoh-v1.0.0/scripts/zenoh_router.sh
ls ros2_ws/src/
ls ros2_ws/install/
```

若已看到 `setup.bash`、`planner`、`mission`、`encoded_stream_rviz`、`ros_video_decoder`，可以先用现有安装继续。换车、换域、换地图或新开终端通常不用编译。缺少课程 Zenoh 脚本时先检查是否使用了正确的课程镜像。

**首次编译或更新需要安装的包时**，在宿主机项目目录运行下面两行。构建结束后再次运行 `./docker.sh` 进入容器。

```bash
cd "$HOME/桌面/Real-world-Multi-agent-Systems/LAB/assignment1"
./docker.sh build
```

脚本会检查机器人模型包、准备 112 的会话模板，再利用已有视频源码或课程依赖构建。Lab Manual 的 `make build` 在容器内执行，会尝试导入视频仓库。若遇到 `destination path '.' already exists and is not an empty directory`，先确认已有源码版本和安装内容，别删除工作区。依赖已完整、只需要重编译时可在容器执行 `make build-local`。启动脚本直接读取的 `launch/nav.launch.py` 有改动时，重启本组 Nav2 即可。

### 1.4 给终端分工

后文每段代码前的字母都指下面的窗口。建议把第一个容器窗口留作 **E**。持续刷日志的窗口保持运行，另开窗口下命令。复制代码时不用复制 `$`、`#` 或提示符。

| 窗口 | 看到的提示符或位置 | 用来做什么 |
|---|---|---|
| **H** | 笔记本 `canaan@...` | 查 IP、查 TCP、打开新的容器终端 |
| **R** | SSH 后的 `ubuntu@raspberrypi` | 启动车端 Humble，运行时保留 |
| **Z** | Docker `/work/assignment1` | 电脑 Zenoh Router，全程保留 |
| **E** | Docker `/work/assignment1` | 主操作窗口，执行检查、采点、任务和报告 |
| **A** | Docker `/work/assignment1` | 地图服务和 AMCL，定位期间保留 |
| **B** | Docker `/work/assignment1` | RViz、相机和标记识别，任务期间保留 |
| **C** | Docker `/work/assignment1` | 仅在手动驾驶时使用 Teleop |
| **D** | Docker `/work/assignment1` | Nav2，自主导航时保留。C 与 D 分时使用 |

**现场准备时**，请按 TA 的安排核对车辆、域、地图、起点、运行区域、速度和停机方法。只操作本组分配的车。实车移动时要有人观察并能执行现场停机操作。通信中断或行为异常时，先按现场流程确认停车，再排查连接。

<a id="ssh"></a>

## Step 2 · 确认 IP 并 SSH 登录

**H｜笔记本 Ubuntu**　连接实验室指定 Wi-Fi 后执行。

```bash
hostname -I
```

本次输出为 `192.168.0.139 172.17.0.1`。`hostname -I` 只查询执行命令的机器。笔记本上的这条命令无法告诉你分配到哪辆车。

| 本次示例 | 含义 | 用在哪里 |
|---|---|---|
| `192.168.0.139` | 笔记本局域网 IP，可能变动 | 查看本机到机器人的 TCP 连接 |
| `172.17.0.1` | 本机 Docker 默认网桥地址 | 不填入实车 SSH 或 Zenoh 的目标地址 |
| `192.168.0.111` | TA 分配的机器人 IP | SSH 和 Zenoh 远端地址 |
| `tb_111` | 机器人在 ROS 2 的命名空间 | 例如 `/tb_111/scan` |
| `78` | 本次实际通信使用的 ROS 域 | 两端配置必须匹配，不能从 IP 尾号推断 |

如果分到 115，只有在 TA 确认地址为 `192.168.0.115` 时才用它。112 之前用过 `tb_112` 和域 `78`，111 的车端配置也曾显示域 `111`，本次连通时用的是 `78`。换车要重新读配置。

**H → R｜新开一个 Ubuntu 终端**，输入这一行并等登录完成。

```bash
ssh ubuntu@192.168.0.111
```

`ubuntu` 是车上的用户。首次登录按 TA 提供的信息核对主机指纹。密码只在终端输入，屏幕不回显字符。看到 `ubuntu@raspberrypi:~ $` 才表示之后的命令在车上运行。若主机密钥提示变化，先核对车辆身份。

<a id="robot-env"></a>

## Step 3 · 检查车端 .env 和运行状态

**R｜树莓派**　如果已经有窗口运行 Humble，保留它，再从 H 按第 2 步登录开一个只读检查窗口。先确认地点。

```bash
hostname -I
cd ~/turtlebot3
pwd
```

本次应看到 `192.168.0.111` 和 `/home/ubuntu/turtlebot3`。出现 `/home/canaan/turtlebot3` 表示还在笔记本。若树莓派目录也不存在，先转到[车端故障](#robot-error)，不要在其他目录运行 make。

```bash
grep -E '^(export )?(ROBOT_NAME|ROS_DOMAIN_ID|USE_CAMERA|CMD_VEL_GUARD|RMW_IMPLEMENTATION)=' .env
docker ps -a
ss -ltn 'sport = :7447'
```

`grep` 只读关键配置。记录实际的车名和域，并确认使用 Humble、相机和速度指令保护。本次配置示例如下。

```text
ROBOT_NAME=tb_111
ROS_DOMAIN_ID=78
USE_CAMERA=true
CMD_VEL_GUARD=true
RMW_IMPLEMENTATION=rmw_zenoh_cpp
```

`docker ps -a` 查看树莓派上的驱动容器。`ss -ltn` 列出本机正在监听的 TCP 端口。若 TA 刚修改过文件，向 TA 核对运行中的容器是否已经加载新参数。容器已启动时也可只读检查。

```bash
docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' turtlebot-tb | grep -E '^(ROBOT_NAME|ROS_DOMAIN_ID|USE_CAMERA|CMD_VEL_GUARD|RMW_IMPLEMENTATION)='
```

<a id="bringup"></a>

## Step 4 · Bring up Humble｜启动车端驱动

**R｜树莓派**　SSH 提供远程终端。Humble 启动后，车上才有程序读取 LiDAR、里程计、相机，并通过车端 Zenoh 提供 ROS 数据。

- **已有 `turtlebot-tb` 为 `Up`，且 `*:7447` 为 `LISTEN`**。保留原窗口，直接进入第 5 步。
- **没有运行中的容器，车端目录完好，现场由你负责启动**。在 R 执行以下命令。
- **容器和端口状态不一致**。先核对驱动窗口里的第一条错误，避免启动第二套驱动。

```bash
cd ~/turtlebot3 && make tb-humble
```

`&&` 保证成功进入目录后才启动。车端 Makefile 使用配套的 Humble 镜像、设备和 `.env` 运行驱动。出现 `Run!`、`Init Odometry` 等日志后，**保留 R 窗口**。不要按 Ctrl+C 腾出这个窗口。

**另一个 SSH 窗口**　按第 2 步再次登录 111，然后复查。

```bash
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Image}}'
ss -ltn 'sport = :7447'
```

应看到 `turtlebot-tb`、`Up`、`turtlebot3-bringup-humble` 和 `LISTEN`。只读窗口可以用 `exit` 退出。车端已准备好，接下来回电脑。

<a id="profile"></a>

## Step 5 · 为电脑配置 111

**E｜电脑容器**　以下文件在 `/work/assignment1`，与车上 `~/turtlebot3/.env` 分开。只修改电脑端当前车辆的文件。

```bash
pwd
ls -la .env*
cat .env.real.111
```

若内容已经和下面第 5.1 节一致，直接到第 6 步。**这份项目的 `./real` 和 `make zenoh-112` 固定使用 112**。本手册对 111 统一写 `make 命令 ENV_FILE=.env.real.111`。如需回到 112，使用[原 112 操作手册](INSTRUCTION.md)。

### 5.1 仅在缺少配置时创建

本机有 `.env.real.112` 时可先查看并复制模板，`cp -n` 保留已有的目标文件。

```bash
cat .env.real.112
cp -n .env.real.112 .env.real.111
```

**仅对刚复制出的 111 模板**执行下面的替换。本例按实际通信时的域 78 写入。其他域要先替换为当天确认的数字。

```bash
sed -i -E \
  -e 's/^export ROBOT_NAME=.*/export ROBOT_NAME=tb_111/' \
  -e 's/^export ROS_DOMAIN_ID=.*/export ROS_DOMAIN_ID=78/' \
  -e 's/session_112\.json5/session_111.json5/' \
  .env.real.111
cat .env.real.111
```

`sed -i` 直接编辑指定文件。若没有模板，可用 VS Code 在 `LAB/assignment1` 新建 `.env.real.111`，保存以下七行。

```bash
export ROBOT_NAME=tb_111
export ROS_DOMAIN_ID=78
export ROS_LOCALHOST_ONLY=0
export USE_SIM_TIME=false
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_SESSION_CONFIG_URI=/work/assignment1/logs/zenoh/session_111.json5
export MAP=maps/my_arena.yaml
```

| 设置 | 为什么需要 |
|---|---|
| `ROBOT_NAME`、`ROS_DOMAIN_ID` | 分别决定话题前缀和发现范围。TCP 已连通但域号填错时，仍可能只看到系统话题 |
| `ROS_LOCALHOST_ONLY=0`、`USE_SIM_TIME=false` | 使用实机通信配置和实际时钟 |
| `RMW_IMPLEMENTATION` | 选择 ROS 2 与 Zenoh 通信的实现 |
| `ZENOH_SESSION_CONFIG_URI` | 指定本机 ROS 节点读取的 JSON5 文件，第 6 步准备 |
| `MAP` | 选择实测地图。YAML 保存分辨率、原点和 PGM 文件名，PGM 保存栅格图像 |

### 5.2 只改域号或换车时

- **仅域号改变**。更新电脑的 `.env.real.111`，在各个直接使用 ROS 命令的终端重新 `source .env.real.111`，重启本组使用旧域的 ROS 节点。地址和端口没变时，保留 Zenoh JSON5 和路由。车端修改需由现场负责人确保已经生效。
- **换车**。按第 2–4 步取得真实参数。创建独立的环境文件和 Session 文件，统一更新后文命令的文件名、车名、话题、TF 前缀、远端 IP 和所选本机端口。以下示例默认始终只有本组这一辆车受控。
- **为什么 `make build` 打印 `tb_37`？** [Makefile](Makefile) 在没有 `ENV_FILE` 时默认读仿真 `.env`。单独 `source` 实机文件并不会改变这个选择。`Lab 7: ArUco Markers and CV` 是项目沿用的标题，以输出中的车名、域号、地图和时间配置为准。

<a id="zenoh"></a>

## Step 6 · 连接课程提供的 Zenoh

这里有两段连接。车上 Humble 已启动，电脑的 ROS 2 节点还需要知道本地路由在哪个端口，以及路由要连哪辆车。

```text
电脑 ROS 2 节点（域 78）
    ↕  session_111.json5 的 connect 地址
电脑 Zenoh Router，监听 127.0.0.1:17448
    ↕  zenoh_router.sh 的远端 TCP 连接
车端 Zenoh Router，192.168.0.111:7447
    ↕
tb_111 的 LiDAR、里程计、相机及底盘驱动
```

### 6.1 H｜检查端口，决定是否已经有路由

```bash
ss -ltn 'sport = :17448'
ss -nt 'dst 192.168.0.111 and dport = :7447'
```

`-l` 只看监听端口，`-t` 选择 TCP，`-n` 显示数字地址。第一条查本机是否有服务监听，第二条查到 111 的出站连接。

| 结果 | 下一步 |
|---|---|
| 第一条只有表头，第二条也没有连接 | 本机 17448 当前空闲，按 6.2、6.3 启动 |
| 确认是本组已有路由，且有 `LISTEN` 和 `ESTAB` | 核对 6.2 的 Session 文件后直接去第 7 步 |
| 只有 `LISTEN` | 回 R 检查 7447、车端容器、IP 及 Wi-Fi，不要重复启动 Z |
| 端口已由其他服务使用、连接归属不清 | 先确认归属。本组若换用空闲端口，必须同步修改 Session、Router 的监听值和检查命令 |

### 6.2 E｜准备本机 Session 文件

JSON5 是允许注释的配置文件。这里保存 ROS 2 客户端要连接的**本机地址**。之前 112 用 17447，本例 111 用 17448。机器人仍监听 7447。

```bash
ls logs/zenoh/
grep -n 'tcp/127.0.0.1' logs/zenoh/session_111.json5
```

如果已经看到 `tcp/127.0.0.1:17448`，直接去 6.3。若缺少 111 文件，先检查 112 的模板。下面第一行仅在模板缺失时从 Humble 默认配置生成它。

```bash
test -s logs/zenoh/session_112.json5 || bash scripts/setup_112.sh --session-only
grep -n 'tcp/127.0.0.1' logs/zenoh/session_112.json5
```

确认模板中有 `tcp/127.0.0.1:17447`，再执行以下两行。第一行只创建缺少的文件，`sed` 替换端口，`>` 把结果写到新文件，保留 112 的模板。

```bash
test -e logs/zenoh/session_111.json5 || sed 's@tcp/127\.0\.0\.1:17447@tcp/127.0.0.1:17448@g' logs/zenoh/session_112.json5 > logs/zenoh/session_111.json5
grep -n 'tcp/127.0.0.1' logs/zenoh/session_111.json5
```

本次输出是 `52: "tcp/127.0.0.1:17448"`。行号可能变化，重点看地址。若文件已有但地址不符，先核实本组端口，再在编辑器修正该项。

### 6.3 Z｜启动电脑端 Router，保持窗口运行

按第 1 步新开一个电脑容器终端。只有 6.1 确认需要新建本组路由时才执行。

```bash
source /opt/ros/humble/setup.bash
ZENOH_CONFIG_OVERRIDE='listen/endpoints=["tcp/127.0.0.1:17448"];connect/endpoints=["tcp/192.168.0.111:7447"]' \
  bash /opt/mas-zenoh-v1.0.0/scripts/zenoh_router.sh
```

第一行加载 ROS 2。后两行合起来是一条命令，反斜线后不要加空格。`ZENOH_CONFIG_OVERRIDE` 只给这次启动传入参数。`listen` 供本机节点连接，`connect` 指向 111。脚本来自课程 Zenoh 工具，不用另外启动 `rmw_zenohd` 或再运行工具目录里的 `make run`。

看到 `Started Zenoh router with id ...` 后，**保持 Z 运行**。按 Ctrl+C 会使这条连接中断。重启 Nav2 时只操作 D。

### 6.4 H｜回笔记本验证两段 TCP

```bash
ss -ltn 'sport = :17448'
ss -nt 'dst 192.168.0.111 and dport = :7447'
```

本次在 H 看到了两行连接记录。

```text
LISTEN  0  1024  127.0.0.1:17448      0.0.0.0:*
ESTAB   0  0     192.168.0.139:60892  192.168.0.111:7447
```

`60892` 是系统分配的出站端口，每轮可不同。`ESTAB` 证明 TCP 已连通。ROS 域和传感器数据还要用下面两步确认。

<a id="topics"></a>

## Step 7 · 加载 ROS 2 并查看 Topics

**E｜主操作窗口**　每个新 Bash 终端都有自己的环境。凡是要直接输入 `ros2 ...` 的电脑容器终端，先加载一次以下三行。同一窗口配置没有变化时无需重复。

```bash
source /opt/ros/humble/setup.bash
source ros2_ws/install/setup.bash
source .env.real.111
```

依次加载 Humble 命令和库、项目已编译的包、111 的通信参数。`source` 在当前窗口加载已有文件，`build` 生成项目安装文件。项目的 ROS 相关 make 目标在自己的子进程中加载所需环境，运行结束不会把 `ros2` 命令留在父窗口。

```bash
echo "$ROBOT_NAME" "$ROS_DOMAIN_ID" "$RMW_IMPLEMENTATION" "$ZENOH_SESSION_CONFIG_URI"
ros2 topic list --no-daemon --spin-time 5
```

应看到 `tb_111 78 rmw_zenoh_cpp /work/assignment1/logs/zenoh/session_111.json5`。原来的 `ros2 topic list` 仍然可用。`--no-daemon` 直接发现当前 ROS 图，`--spin-time 5` 留出 5 秒收集信息。加上 `-t` 还能查看消息类型。

```bash
ros2 topic list -t --no-daemon --spin-time 5
```

关注 `/tb_111/scan`、`/tb_111/odom`、`/tb_111/camera/video_encoded`、`/tb_111/cmd_vel`、`/tf`、`/tf_static`。此时尚未启动定位，允许没有 `/map`。

**只有 `/parameter_events` 和 `/rosout` 时**，先在 H 复查 6.4，再在 E 核对以下输出。确认车端实际域与电脑一致。本次曾经 TCP 正常但域号不匹配，改为 78 并重新加载后恢复。

```bash
env | grep -E '^(ROS_|RMW_|ZENOH_)'
grep -n 'tcp/' "$ZENOH_SESSION_CONFIG_URI"
ros2 pkg prefix rmw_zenoh_cpp
ros2 pkg list | grep -E 'encoded|video|camera|aruco'
```

若出现 `timeout: failed to run command ‘ros2’: No such file or directory`，先在这个窗口重新执行第 7 步的三行 `source`。若仍找不到，确认提示符是 `/work/assignment1`，且没有进入树莓派或另一个容器。

<a id="hardware"></a>

## Step 8 · Hardware Check 和发布者检查

**E｜以下命令不发送移动目标。**

```bash
make status ENV_FILE=.env.real.111
make check-hardware ENV_FILE=.env.real.111
make inspect ENV_FILE=.env.real.111
```

1. `status` 读取本地配置、地图指纹与采点进度。首次 `Survey: 0/7 recorded` 正常。只看这行不能确认车在线。
2. `check-hardware` 最多等待约 12 秒，检查实时激光、里程计、车体与雷达之间的 TF，以及 `cmd_vel` 上的 Humble Twist 订阅者。通过时显示 `Ready: /tb_111/scan, /tb_111/odom, TF and Twist.`。
3. `inspect` 查看实时里程计坐标框、已有发布者和地图内容，决定要启动哪些服务。

| 话题 | 只启动了驱动时 | 启动本组服务后 |
|---|---|---|
| `/map` | 0，提示 `No /map data` 正常 | A 启动后 1，且应显示 `Live /map matches the selected physical map.` |
| `/tb_111/camera/video_encoded` | 1，通常来自 `/tb_111/camera` | 保持 1，仍需检查画面 |
| `/tb_111/vision/observations` | 0 | B 启用识别后 1，通常来自 `/rviz` |
| `/tb_111/cmd_vel` | 0 个发布者 | 手动或自主控制时只允许本组当前控制源 |

看到 `Ready` 和 `cmd_vel publishers: 0` 可以同时成立。前者检查车上是否有接收指令的**订阅者**，后者统计目前有多少**发布者**发送指令。发现其他组的地图或控制节点时，先确认域及归属，不关闭其他人的进程。

<a id="localise"></a>

## Step 9 · Localisation、RViz 和初始位姿

### 9.1 A｜发布实测地图并启动 AMCL

先在 E 查看 `make inspect ENV_FILE=.env.real.111`。已有本组匹配的地图和 AMCL 时复用。如果还没有地图服务，就在新开的 A 容器终端启动定位。

```bash
cat maps/my_arena.yaml
make localise ENV_FILE=.env.real.111
```

本例 YAML 的 `image` 指向同目录的 `my_arena.pgm`。地图为 106 × 112 格，每格 0.05 m，原点为 `[-3.56, -2.33, 0]`。Map Server 发布 `/map`，AMCL 结合地图、里程计和激光估计位姿。收到地图后如提示 `Please set the initial pose`，保留 A，继续开 B。出现 `Aborting bringup` 时先排查第一条错误。

### 9.2 B｜打开 RViz

**E 确认视觉发布者为 0 时**，在新开的 B 容器终端启动带相机的 RViz。

```bash
LIBGL_ALWAYS_SOFTWARE=1 make rviz ENV_FILE=.env.real.111
```

这会使用软件渲染，适合本机显卡驱动报错的情况。若已有一个本组认可的视觉发布者，需要另一窗口看地图时，改为只开地图。**这两种命令选一个。**

```bash
LIBGL_ALWAYS_SOFTWARE=1 make rviz-map ENV_FILE=.env.real.111
```

### 9.3 在 RViz 标定机器人实际位置

1. 将车按现场安排放在指定起点。把 `Global Options → Fixed Frame` 保持为 `map`，勾选 Map、Scan、Robot。还没启动 Nav2 时，Global Costmap 可能没有数据。
2. 点击 **2D Pose Estimate**，在地图对应的车底中心按住左键，沿实车车头方向拖出箭头后松开。该操作给 AMCL 一个初始估计，不会写入采点文件。
3. 等几秒，看多处激光点能否同时贴合墙面、墙角，车头朝向是否一致。必要时取消勾选 Global Costmap 方便观察。`Views → Angle` 仅旋转观察视角。
4. 地图画出来时，`map → odom` 变换仍可能尚未建立。初始定位前出现 `Frame [map] does not exist` 或 `base_scan ... queue is full` 时，先完成定位，再看警告是否持续。

**E｜回主窗口验证**

```bash
make inspect ENV_FILE=.env.real.111
timeout 8s make pose ENV_FILE=.env.real.111
```

`pose` 连续查询 `map → tb_111/base_footprint`。取 Translation 前两项作为 x、y，单位米。取 RPY (radian) 第三项作为 yaw，单位弧度。开头短暂等待变换、末尾因 `timeout` 显示 `Terminated` 都可能正常，关键是中间有连续可信的读数。一直没有读数时看[TF 排查](#tf-check)。

<a id="camera"></a>

## Step 10 · 检查相机和 ArUco 识别

**B｜RViz**　展开 CameraStream，选 `/tb_111/camera/video_encoded`，勾选 `Enable ArUco`，核对字典 `DICT_4X4_50`。相机画面、标记边框和标签分别说明解码和识别情况。电脑有画面后，还需确认 Mission 收得到数据。

**E｜按第 7 步加载过环境的窗口**

```bash
make inspect ENV_FILE=.env.real.111
make check ENV_FILE=.env.real.111
timeout 10s ros2 topic echo /tb_111/vision/observations std_msgs/msg/String --once --full-length --qos-reliability best_effort
```

- 期望一个 `/vision/observations` 发布者，完整名称带 `/tb_111`。`CAMERA_TOPIC: <unset>` 时项目默认检查 observations。
- `PASS: three advancing image stamps; 720x480; frame tb_111/camera_optical_frame` 表示图像时间戳在更新。起点没有标牌时也可以通过。
- `--once` 取一条，`--full-length` 显示完整字符串，显式提供消息类型可以解决自动判断类型失败的问题。`best_effort` 用于诊断订阅。

若单次读数是空列表，把相机对准标牌后连续观察几秒。以下命令用时限自动结束。

```bash
timeout 8s ros2 topic echo /tb_111/vision/observations std_msgs/msg/String --full-length --qos-reliability best_effort
```

| 消息字段 | 本次观察和含义 |
|---|---|
| `status`、`ids`、`labels` | `LIVE`、`[23]`、`["apple"]` 表示这帧读到苹果。`NO_MARKER`、`[]` 表示这帧没读到牌 |
| `reason`、`frame_id` | 解释未识别原因和相机坐标框 |
| `image_width`、`image_height` | 本次图像为 720 × 480 |
| `source_stamp_ns`、`clock_now_ns` | 图像源时间与当前时间，单位纳秒。核对时间戳是否前进 |
| `source_age_s`、`received_age_s`、`received_count` | 图像源时间距现在的秒数、距最近接收的秒数、累计接收计数 |

实机任务默认在停稳后要求三帧新鲜、时间戳递增、各自只有一个且相同的 ID 和标签。单帧绿色框不能代表这站已经确认。当前字典映射为 `7 → banana`、`23 → apple`、`42 → strawberry`。水果和房间的对应关系由当轮读牌得出。

### 有发布者但 No Image，或画面卡顿

**E** 依次检查视频包的头、接收频率和带宽。以下读数只说明接收情况，不能单独判断显示延迟。

```bash
timeout 10s ros2 topic echo /tb_111/camera/video_encoded --once --field header --qos-reliability best_effort
timeout 10s ros2 topic hz /tb_111/camera/video_encoded
timeout 10s ros2 topic bw /tb_111/camera/video_encoded
```

本次测得约 30 条视频消息每秒，约 187–196 KB/s。若接收稳定而 RViz 卡顿，可将 `Global Options → Frame Rate` 从 30 降到 15，观察显示是否改善。它只调 RViz 渲染频率。相机无消息先查第 4、6、7 步，有消息无画面再核对 Topic、解码包和 B 的日志。

<a id="survey"></a>

## Step 11 · 测量并保存七个位姿

**E｜先看已有记录并备份。**

```bash
make status ENV_FILE=.env.real.111
cat config/real_mission.yaml
mkdir -p logs
cp -n config/real_mission.yaml "logs/real_mission_$(date +%Y%m%d_%H%M%S).yaml"
```

`Survey: 7/7 recorded` 表示七个位置已填写。同一地图、同一场地且点位仍有效时，**跳到第 12 步**。换水果牌不需要重测房间。若地图原点、分辨率或图像变化，保留旧配置并用新地图重新测量。不要删除 `survey_map_sha256` 来绕过检查。

### 11.1 E｜先保存指定起点

确认起点和车头方向符合现场要求，机器人已经停稳且激光与地图吻合。

```bash
timeout 8s make pose ENV_FILE=.env.real.111
make record-pose ENV_FILE=.env.real.111 POINT=start
make status ENV_FILE=.env.real.111
```

`pose` 只显示当前值。`record-pose` 会核对实时地图、静止反馈和最新 TF，然后将 `[x, y, yaw]` 保存到 [config/real_mission.yaml](config/real_mission.yaml)。看到 `Saved start` 后再离开。首次采点此时应为 `1/7`。

### 11.2 C｜用键盘移动到下一点

**以下操作会控制实车。** 确认现场允许移动，区域已清空，有人能及时停机。先在 E 运行 `make inspect ENV_FILE=.env.real.111`，确认 D 的 Nav2 已停止、`/tb_111/cmd_vel publishers: 0`。然后在新开的 C 容器终端启动键盘遥控。

```bash
make teleop ENV_FILE=.env.real.111
```

保持键盘焦点在 C，以当前程序提示为准。通常 W/X 增减线速度，A/D 调整转向，空格或 S 停车。松开按键后车仍可能继续运动。每到一处先按空格，目视确认完全停稳，才切换到 E 记录。结束遥控时在 C 按空格停车，再按 Ctrl+C 退出。仅按空格时控制节点仍存在。

### 11.3 E｜每停车一次，只执行对应点的一条保存指令

`view` 是入口读牌时的车体位姿，车头必须能看清单块牌。`goal` 是进入同一房间后能完全停车的位姿。两点的直线距离至少 0.30 m。它们都记录车底中心和车头朝向，无法从标记 ID 直接推算。

每个入口先检查视觉和位姿。确认 `LIVE`、单一 ID 与水果标签一致，保存画面。停车点核对实际空间和位姿即可。

```bash
make check ENV_FILE=.env.real.111
timeout 8s ros2 topic echo /tb_111/vision/observations std_msgs/msg/String --once --full-length --qos-reliability best_effort
timeout 8s make pose ENV_FILE=.env.real.111
```

| 顺序 | 实车停放位置 | 在 E 执行的命令 |
|---|---|---|
| 2 | 房间 1 入口 | `make record-pose ENV_FILE=.env.real.111 POINT=view1` |
| 3 | 房间 1 内部 | `make record-pose ENV_FILE=.env.real.111 POINT=goal1` |
| 4 | 房间 2 入口 | `make record-pose ENV_FILE=.env.real.111 POINT=view2` |
| 5 | 房间 2 内部 | `make record-pose ENV_FILE=.env.real.111 POINT=goal2` |
| 6 | 房间 3 入口 | `make record-pose ENV_FILE=.env.real.111 POINT=view3` |
| 7 | 房间 3 内部 | `make record-pose ENV_FILE=.env.real.111 POINT=goal3` |

每次看到 `Saved` 再回 C 前往下一处。最后在 E 确认七个点已保存。

```bash
make status ENV_FILE=.env.real.111
cat config/real_mission.yaml
```

本次实测三个房间的观察点到停车点约为 0.465、0.301、0.401 m。房间 2 很接近下限，需要现场确认实际停车深度。程序检查点所在栅格与两点距离，车身能否通过仍需实测。

### 11.4 只重测 Start，保留其余六点

每轮尽量回到相同的指定起点。若手动搬过车，先在 B 重新做 **2D Pose Estimate**。若只是定位估计有偏差，应先修正定位，保留原起点。程序会比较当前位姿与 `start_pose`，默认允许平面距离误差 ≤ 0.25 m、朝向差 ≤ 0.35 rad（约 20°）。这是项目的检查阈值，场地起点仍按 TA 指定。

**只有确实需要重测获准的起点时**，在 E 备份并核对实车停稳、地图对齐，再单独更新起点。

```bash
cp -n config/real_mission.yaml "logs/real_mission_$(date +%Y%m%d_%H%M%S).yaml"
make record-pose ENV_FILE=.env.real.111 POINT=start REPLACE=true
make status ENV_FILE=.env.real.111
```

`REPLACE=true` 允许覆盖指定点。已完成七点时仍应显示 `7/7`。之前实测起点为 `[-0.611934, 0.132915, 1.10952]`，这是历史示例，不要用它代替现场测量。

<a id="nav"></a>

## Step 12 · 从手动控制切换到 Nav2

### 12.1 E｜确认车辆回到起点，遥控已退出

采完 Goal3 后，先在现场安排下回到指定起点。若使用 C 遥控返回，按空格确认完全停稳，再按 Ctrl+C 退出 C。若已搬动车辆，按 9.3 重新初始化定位。保持 R、Z、A、B 运行。

```bash
make inspect ENV_FILE=.env.real.111
timeout 8s make pose ENV_FILE=.env.real.111
make before-nav ENV_FILE=.env.real.111
```

确认实际位姿符合已记录起点，激光对齐，速度发布者为 0。程序应输出 `PASS: tb_111 graph before nav`。若 Nav2 已经在运行，跳到 12.3 核对现有节点，无需再启动一套。

### 12.2 D｜启动导航服务

在单独的容器终端启动，经现场确认后保持 D 运行。

```bash
make nav ENV_FILE=.env.real.111
```

`make nav` 先检查硬件及节点，再启动规划器、控制器、行为树、速度平滑与碰撞监测等服务。规划器通过桥接节点请求项目的 Python A* 路径。看到 `Managed nodes are active` 后回 E。此时尚未发送目标，不要开 Teleop 或在 RViz 同时发目标。

### 12.3 E｜确认导航和视觉已就绪

若这是新窗口，先加载[第 7 步](#topics)的三行环境。

```bash
ros2 lifecycle get /controller_server
ros2 lifecycle get /bt_navigator
ros2 action list | grep navigate_to_pose
make before-mission ENV_FILE=.env.real.111
make check ENV_FILE=.env.real.111
```

前两条应各显示 `active [3]`，第三条应有 `/navigate_to_pose`。最后两项应看到 `PASS: tb_111 graph before mission` 和 `PASS: three advancing image stamps`。

| 检查 | Nav2 节点的预期状态 | 速度指令发布者 |
|---|---|---|
| `before-nav` | 启动前，controller、planner、BT、collision monitor 各 0 个 | 0 |
| `before-mission` | 服务启动后，上述节点各 1 个，视觉发布者 1 个 | 1 |

这两个检查针对不同阶段。前一个通过后才启动 D，后一个通过后才开始下一步。若中途断开了 Zenoh 或重启过驱动，先重新验证通信、地图、位姿和控制节点。

<a id="mission"></a>

## Step 13 · 选择短测或完整 Task 1

**下面的 `first-room` 和 `mission` 都会让实车自主移动。** 在 E 每次只执行一项，确认本组获准移动、路径畅通、有人观察并能随时执行现场停机操作。开始前先录像。运行过程中保留 R、Z、A、B、D。不要同时遥控或另发目标。

### 13.1 首次短测，验证从起点到 View1

```bash
make first-room ENV_FILE=.env.real.111
```

目标是 `rooms.room_1.view_pose`，程序会核验起点，自动规划至第一个入口，停车确认一块牌。短测不用设置水果，不进停车点。以下消息表示短测成功。

```text
PASS: first room sign confirmed. No parking requested.
```

**到这里短测已经结束。** 要跑完整版，先按[复跑步骤](#repeat)回起点。不能从 View1 接着发完整任务。此前已验证短测时，可直接准备完整任务。

### 13.2 完整任务，先输入并验证本轮目标

**E｜以下两条只检查设置，不会移动车辆。** 输入本轮指定的小写英文水果名，按回车。当前可选 `apple`、`banana`、`strawberry`。例如输入 `apple`，无需引号。

```bash
read -r -p '本轮目标水果 > ' FRUIT
```

输入后按回车，等提示符重新出现，再单独执行验证命令。

```bash
make verify-mission ENV_FILE=.env.real.111 TARGET_FRUIT="$FRUIT"
```

期望显示 `PASS: target=...`，并列出三个观察点和停车点。配置文件的 `target_fruit: null` 可以保留，命令行的 `TARGET_FRUIT` 传入本轮目标。若显示错误或水果不对，先核对目标、地图与七个位姿。

在**同一个 E 窗口**用 `echo "$FRUIT"` 核对目标。确认无误且车仍在规定起点后，只启动一次完整任务。

```bash
make mission ENV_FILE=.env.real.111 TARGET_FRUIT="$FRUIT"
```

若现场指定苹果，上面这行就等价于 `make mission ENV_FILE=.env.real.111 TARGET_FRUIT=apple`。不要把两种写法都执行。

| 观察阶段 | 期望看到什么 | 实验应记录什么 |
|---|---|---|
| 起点检查 | `Trial: logs/REAL/...`，相机有新帧，起点位姿通过 | 目录名、实际目标和标牌布局 |
| 三个观察点 | 按 View1 → View2 → View3 依次出现 `Verified map pose` 和各站的 ID、标签 | RViz 路径、停车姿态、位置和朝向误差、识别画面 |
| 选房间 | 三站确认后出现 `Parking in room_X` | 房间是否与本次真实目标匹配 |
| 房间内停车 | `PASS: parked in Room X for ...` | 现场核实车身进入正确房间且已停稳，再结束录像 |

[任务代码](exercises/autonomous_search.py) 会读完三个房间，即使第一个就匹配也会继续。停车后核实静止反馈，再检查新帧。重复标牌、无法确认读数、目标不唯一或导航失败都会影响结果。默认单站读牌窗口为 10 秒，单个导航动作等待上限为 180 秒。若动作异常、取消失败或停车状态不明，立即按现场停机流程处理，记录失败原因。

<a id="report"></a>

## Step 14 · 导出记录、复跑与收尾

### 14.1 E｜每轮实验后检查证据

```bash
make report ENV_FILE=.env.real.111
cat logs/REAL/summary.json
cat logs/REAL/trials.csv
cat logs/REAL/stops.csv
ls -1dt logs/REAL/*/
```

`report` 汇总 [scripts/report.py](scripts/report.py) 读取到的实机记录。保留 `ENV_FILE`，否则默认会汇总 SIM。主机也可以直接打开 `LAB/assignment1/logs/REAL/`。

| 文件 | 用途 |
|---|---|
| 每个 Trial 的 `report.json` | 保存起点、目标、到达误差、标牌和时间戳、耗时、停车状态及失败原因 |
| 每个 Trial 的 `trajectory.csv` | 记录按时间采样的实际地图坐标 |
| 每个 Trial 的 `trajectory.svg` | 导出时根据可用采样和匹配的地图绘图，A 代表起点，1–3 代表观察点，P 代表停车点 |
| `trials.csv` 和 `stops.csv` | 每轮、每站一行，便于比较任务时间、误差和识别结果 |
| `summary.json` | 完整任务成功率和成功轮次平均耗时。短测另列，已建立 Trial 的失败或未完成任务计入完整任务分母 |

**本次 111 实机示例**。以下为已有记录，之后按控制台打印的 Trial 名替换目录。

```bash
cat logs/REAL/20261214T174232_893072Z/report.json
cat logs/REAL/20261214T174509_979474Z/report.json
head logs/REAL/20261214T174509_979474Z/trajectory.csv
```

| 短测记录 | 实际观察 |
|---|---|
| `174232_893072Z` | 起点位置差约 1.3 cm，朝向差约 25.3°，超过阈值。任务在发出导航目标前退出 |
| `174509_979474Z` | 重新核对定位后到达 View1，位置误差 0.093 m，朝向误差 0.125 rad，读到 ID 7、banana，耗时 34.811 s，确认停车 |

这两轮都是 `first-room`，不能据此声称已完成三个房间的正式任务。另行保存现场视频、标牌真实布局和人工判定结果。日志不会自动录视频。若在创建 Trial 前就失败，手动记录检查错误。

<a id="repeat"></a>

### 14.2 再跑一轮

1. 确认上一轮已结束且实车完全停稳。需要手动返回时先在 **D** 停止 Nav2，等进程退出。在 E 用 `make inspect ENV_FILE=.env.real.111` 确认没有速度发布者。
2. 按现场安排返回同一个指定起点。使用遥控则按 11.2 操作并退出 C。搬动过车就在 B 重新做 2D Pose Estimate。车端驱动、Zenoh、定位和 RViz 正常时保留。
3. 回到第 12 步，核对起点、激光和导航节点。每轮重新设置并验证目标。只有真实测点变化时才用 11.4 重测，避免把当前停车位置直接当成新起点。

### 14.3 当天收尾

确认已停稳，导出记录，结束本组任务或遥控，依次结束自己启动的 D、B、A，再结束 Z。R 由启动驱动的人按现场步骤处理。若 TA 负责启动，留给 TA 管理。完成后用 `exit` 退出 SSH 或当前容器 Shell。确认容器没有其他任务时，才在 H 停止电脑端容器。

```bash
sudo docker stop comp0182-assignment1
```

下次从第 1 步重新进入，不需要删除容器、卷、地图或七点配置。

## 附录 A · 现场故障排查

<a id="robot-error"></a>

### A1 · 车端 Error 137、getcwd 或目录消失

本次 111 在短测之后曾出现 `make tb-humble ... Error 137`，重新启动时出现 `getcwd: No such file or directory` 和 `No rule to make target 'tb-humble'`。先确认车已按现场要求停稳。**R｜在 SSH 窗口**用以下命令检查目录、镜像和监听状态。

```bash
cd ~
hostname -I
pwd
ls -la
docker ps -a
docker images
find /home/ubuntu /opt -maxdepth 4 -type d -name turtlebot3 2>/dev/null
ss -ltn 'sport = :7447'
```

- `cd ~` 离开失效的工作目录。确认 IP 对应本组实车。若原目录仍在，重新进入并核对 `ls -la`、`make help` 及第 3 步的配置。只有确认无重复驱动且可由你启动时才按第 4 步操作。
- `137` 常与进程被强制结束有关，单凭它不能判断是内存不足还是人为停止。`docker ps -a` 查看容器，`docker images` 查看镜像。课程启动命令可在退出后自动移除容器。
- 若只剩 `turtlebot3-bringup-humble:1.4.0-arm64`，没有车端项目目录、没有容器且 7447 不监听，镜像本身无法恢复丢失的车端配置。请 TA 恢复对应版本的启动目录和该车参数，再从第 3 步检查。不要凭镜像名猜设备映射、单独裸跑镜像、执行 `make bootstrap` 或重刷固件。
- 车端恢复后先看 H 的 `ESTAB`，再做第 7、8、9 步。重新核对 AMCL 后才继续任务。笔记本的地图、已有 Trial 和七点配置不用因这次断连而删除。

### A2 · 通信、构建和显示

| 现象 | 处理方法 |
|---|---|
| `Unable to connect to a Zenoh router` | 在 H 执行 6.4。若 Z 曾按 Ctrl+C，且端口已空闲，仅按 6.3 重开 Z，已有正确的 Session 文件不用重建 |
| `no live LaserScan`、`no live Odometry` 和 `no ... Twist subscriber` 同时出现 | 优先看 R 的容器和 7447、H 的两段 TCP、E 的 ROS 域与 Session。确认通信后再跑 `check-hardware` |
| 修改域号后仍只能看到两个系统话题 | 核对运行中的车端域，重新加载第 7 步，再重启使用旧参数的本组节点。确认命令没有混用 `tb_112` |
| `Could not determine the type` | 先用 `make inspect ENV_FILE=.env.real.111` 和带 `-t` 的话题列表核对发布者与类型。对 observations 使用第 10 步的显式 `std_msgs/msg/String` |
| `rcl_shutdown already called` 或 `KeyboardInterrupt` | 若仅在 Ctrl+C 后出现，先看中断前最早的错误。主动中断的清理日志不能说明检查已通过 |
| 终端只显示 `>` | 未闭合引号或反斜线造成续行。在等待输入的这个窗口按 Ctrl+C 取消，重新复制完整命令 |
| `Invalid MIT-MAGIC-COOKIE-1` | 在 H 检查 `echo "$DISPLAY"` 和 1.2 的 Xauthority 挂载是否仍对应当前 Ubuntu 桌面会话，按课程方法更新显示授权 |
| RViz 闪退、GLSL 或模型报错 | 车停稳后核对地图能否显示。仅在 B 重新用软件渲染打开并复查识别。若缺 `turtlebot3_description`，在 H 按 1.3 检查构建。若容器确实只缺模型包，可在容器运行 `apt-get install -y --no-install-recommends ros-humble-turtlebot3-description` |

<a id="tf-check"></a>

### A3 · TF、地图和 Start differs from the surveyed start

**E｜按第 7 步加载环境后，保持车体静止，逐条观察。**

```bash
timeout 15s ros2 run tf2_ros tf2_echo tb_111/odom tb_111/base_footprint
timeout 8s ros2 run tf2_ros tf2_echo tb_111/base_footprint tb_111/base_scan
timeout 8s ros2 run tf2_ros tf2_echo map tb_111/odom
timeout 8s ros2 run tf2_ros tf2_echo map tb_111/base_footprint
```

前两条看里程计和雷达相对车体的变换。第三条看 AMCL 是否把里程计系接到了地图。最后一条就是 `make pose` 查询的整体位姿。若前三段中只有地图那段缺失，回到 A 检查地图和 AMCL，确认已对真实车位给出初始估计。

起点检查失败时，先看本轮 `report.json` 的 `START.planned` 和 `START.measured`。位置接近也可能因朝向超差失败。若静止时 yaw 持续变化，比较上述各段随时间的变化。几秒的读数不能确定漂移原因。不要用错误的 2D Pose Estimate 强行让数值通过检查。

### A4 · Nav2 节点缺失或重名

**E** 先查节点，后查本容器内进程。

```bash
ros2 node list --no-daemon --spin-time 5 | sort
ros2 node list --no-daemon --spin-time 5 | grep planner
ps -ef | grep '[p]lanner_server'
make inspect ENV_FILE=.env.real.111
```

- `before-nav` 报 `found 1, expected 0`，检查 D 是否仍运行或尚未完全退出。已有正常导航服务就做 12.3。只有速度发布者不符时，先看 C 是否只停车而没有退出。
- `before-mission` 报 `found 0, expected 1`，检查 D 是否已退出，确认 Z、硬件和 AMCL 正常后再按 12.2 启动一次。
- `/planner_server found 2, expected 1`，正常应分别看到 `/planner_server`、`/student_planner` 和 `/student_planner_bridge`。本次曾因同一进程里的桥接节点也被重命名而出现同名节点。当前 [nav.launch.py](launch/nav.launch.py) 已用 `name=None if executable == "planner_server" else executable`。若仍重名，先查本组进程、启动文件和域中是否有其他同名服务，保留原有检查条件。

## 附录 B · 112、仿真与参考资料

**回到 112 时**，按 [112 操作手册](INSTRUCTION.md) 核对 `.env.real.112`、`session_112.json5`、本机 17447 和车端 `192.168.0.112:7447`。在该配置下 `./real status`、`./real check-hardware`、`./real inspect` 才会检查预期的车。`./real zenoh-112` 只用于连接 112。

**没有实车时**，另开干净容器终端，勿加载实机环境。只在与实机隔离的仿真环境运行下列命令。它们依次进行离线测试、地图核验、自动仿真和仿真报告导出。

```bash
make check-offline
make check-map
make sim-test TARGET_FRUIT=strawberry
make report
```

仿真使用 `maps/arena.yaml`、`config/sim_mission.yaml` 和 `logs/SIM`。手动观察时，五个独立仿真终端依次运行 `make sim`、`make localise`、`make nav`、`LIBGL_ALWAYS_SOFTWARE=1 make rviz`，在 RViz 选择 `/tb_37/camera/video_encoded` 并启用 ArUco。在第五个终端执行 `make check`，核对起点后执行 `make mission TARGET_FRUIT=strawberry`。

**课程与项目文件**

- [课程任务概览](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/README.md#the-challenge)、[Lab 7 单车搜索](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/7/README.md)、[Lab 9 实机短测](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/9/README.md) 和 [报告指南](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/REPORT_GUIDE.md)。
- 电脑端查 [docker.sh](docker.sh)、[Makefile](Makefile)、[real](real)、[采点和检查代码](scripts/survey.py) 及容器中的 `/opt/mas-zenoh-v1.0.0/README.md`。
- 车端查树莓派 `~/turtlebot3/README.md`。本次车端镜像对应的 [MAS Staff v1.4.0 发布页](https://github.com/rusty-vibess/mas_staff/releases/tag/turtlebot3-v1.4.0) 可供 TA 核对版本。

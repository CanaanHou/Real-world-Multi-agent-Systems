# Task 1 实机操作手册｜TurtleBot3 112

**适用于独立项目 `LAB/assignment1`。** 本次任务从指定起点出发，按 1、2、3 的顺序在三个房间入口停车读牌，再驶入目标水果所在的房间并停车。以下命令按现场操作顺序排列。每段先看窗口名称，只复制该窗口的命令。

## 今天从哪一步开始

- **第一次从关机状态开始**。从第 1 步核对车端 bringup，接着在电脑上启动 Docker 和 Zenoh。
- **TA 已经启动了 Humble**。保留车端进程，直接从第 2 步开始。已确定车名和域号时可以跳过 SSH。
- **今天的地图和 RViz 仍在运行，车还未放到起点**。在 E 窗口运行 `./real inspect`。若实时地图吻合、已有本组的识别窗口，直接去第 6 步。把车放到起点后再设初始位姿，无需重启整套程序。
- **已经测完七个点，再跑一轮**。按第 11 步回到起点，核对地图和点位，再做第 9、10 步。

**现场约定**　先向 TA 确认分配的车、通信域、地图、起点和朝向、标记字典、允许运行区域、速度和停机方法。确认没人同时控制 112。遇到非预期运动、通信中断或无人能确认停车时，立即执行现场停机流程并告知 TA。不要把 Ctrl+C、关掉窗口或网络断开当作已经停车的证据。

## 三种命令环境和窗口分工

| 窗口 | 在哪里 | 用途与保留时间 |
|---|---|---|
| H | 笔记本 Ubuntu，提示符以 `canaan@...` 开始 | 连接实验室网络、SSH、检查 TCP、进入 Docker |
| R | SSH 后的树莓派，提示符以 `ubuntu@raspberrypi` 开始 | 核对或按 TA 指示启动驱动。若由这个窗口启动，保留到收尾 |
| Z | 笔记本 Docker 的 `/work/assignment1` | 运行一个 Zenoh 路由。已有可用路由时跳过新建 Z |
| E | 同一容器，新终端 | 主操作窗口，用于检查、采点、运行任务、导出日志 |
| A | 同一容器，新终端 | 地图和 AMCL，定位期间一直开着 |
| B | 同一容器，新终端 | RViz，查看地图并给出初始位姿。需要时兼管相机识别 |
| C | 同一容器，新终端 | 手动遥控，仅采点或返回起点时使用 |
| D | 同一容器，新终端 | Nav2 自动导航。C 与 D 不同时运行 |

**本次实测配置（2026-12-14）**

| 项目 | 112 使用的值 |
|---|---|
| 树莓派地址、车名、ROS 域 | `192.168.0.112`、`tb_112`、`78` |
| 车端 ROS 版本 | Humble，`USE_CAMERA=true`，`CMD_VEL_GUARD=true` |
| 电脑容器 | `comp0182-assignment1`，Linux host 网络，工作目录 `/work/assignment1` |
| 电脑实机配置 | `.env.real.112`，`USE_SIM_TIME=false`，`ROS_LOCALHOST_ONLY=0`，`RMW_IMPLEMENTATION=rmw_zenoh_cpp` |
| 扫描地图 | `maps/my_arena.yaml` 引用同目录 `my_arena.pgm`，106 × 112 格，每格 0.05 米，原点为 [-3.56, -2.33, 0] |
| 七点与标记对照 | `config/real_mission.yaml`，使用本场地图实测，不能套用仿真或其他地图的坐标 |

域号和 IP 尾号是独立的。不要凭 112 推断 ROS 域。若 TA 改派了另一辆车，先按新车地址核对配置，暂停使用这里固定指向 112 的路由。

## 1　车端 bringup 与 SSH

### 1.1　H 窗口登录树莓派

把电脑接入 TA 指定的实验室局域网，请 TA 确认车辆供电和分配情况。在笔记本 Ubuntu 打开终端，输入下面一行，先等登录成功。

```bash
ssh ubuntu@192.168.0.112
```

SSH 让这个窗口在车上执行命令。首次连接请和 TA 核对主机指纹。输入车端密码时没有字符回显。密码只在终端输入。若出现主机密钥变化提示，先核实机器人身份。

### 1.2　R 窗口检查车端

确认提示符已变为 `ubuntu@raspberrypi` 后再执行。若看到 `/home/canaan/turtlebot3` 找不到，说明还在笔记本。

```bash
hostname -I
cd ~/turtlebot3
grep -E '^(export )?(ROBOT_NAME|ROS_DOMAIN_ID|USE_CAMERA|CMD_VEL_GUARD)=' .env
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Image}}'
ss -ltn 'sport = :7447'
```

地址应包含 `192.168.0.112`。检查配置与当日分配一致。运行中的车端容器通常显示 `Up`。端口 `7447` 显示 `LISTEN`，表示车端路由在监听。仍需在电脑检查实际消息。

- **TA 已启动**。不要运行第二次 bringup。若本窗口仅用于查看，可以输入 `exit` 回到笔记本。保留 TA 正在运行驱动的窗口。
- **车端尚未启动，且 TA 让你启动**。只在 R 窗口执行下面两行。若 TA 负责启动则请 TA 完成此步。

```bash
cd ~/turtlebot3
make tb-humble
```

这会准备并运行 Humble 驱动容器，提供车端 Zenoh 路由、激光、里程计和已启用的相机。出现持续日志时保留 R，另开电脑终端继续。要复查状态，可再开一个 SSH 窗口重复 1.2 的只读命令。不要在驱动窗口按 Ctrl+C 腾出命令行。

若车名为 `tb_NO_NAME`、域号不符、驱动已退出、OpenCR 版本检查失败或车端端口一直不监听，先交给 TA 处理。日常操作无需执行 `make bootstrap`、刷固件或更改车端配置。

## 2　电脑进入独立 Docker 工作区

**H → E**　新开一个 Ubuntu 终端。以后每次说“新开容器窗口”都在笔记本执行下面两行。

```bash
cd "$HOME/桌面/Real-world-Multi-agent-Systems/LAB/assignment1"
./docker.sh
```

若提示无权访问 Docker，在同一目录改用 `sudo ./docker.sh`。脚本会启动或进入当前项目容器。已运行时也可以从宿主机直接进入。

```bash
sudo docker exec -it -w /work/assignment1 comp0182-assignment1 bash
```

**E 窗口**　见到 `/work/assignment1` 后执行以下检查。

```bash
pwd
cat .env.real.112
ls ros2_ws/install/setup.bash /opt/mas-zenoh-v1.0.0/scripts/zenoh_router.sh
ls maps/my_arena.yaml maps/my_arena.pgm logs/zenoh/session_112.json5
./real status
```

`./real` 自动读取本项目的 `.env.real.112`。默认的 `.env` 只供仿真使用。首次 `Survey: 0/7 recorded` 表示尚未量点，此时可以继续连接和定位。

- 本机已经构建。仅当缺少构建结果或更新了安装内容时，先在**宿主机**项目目录执行 `./docker.sh build`。需要已配置好的课程镜像和 X11 授权。缺少权限时用 `sudo ./docker.sh build`。
- 若只缺会话文件，在 **E** 运行 `bash scripts/setup_112.sh --session-only`，不用更改车名和域号。
- 如果车仍是 112，但 TA 改了车名或域号，在 **E** 运行 `bash scripts/setup_112.sh`，依提示输入完整车名和域号，核对后再覆盖。重启使用旧参数的本组节点。该脚本只改电脑配置，车 IP 仍固定为 112。

## 3　连接今天提供的 Zenoh（Z 窗口）

SSH 用于登录和管理。激光、相机、定位等 ROS 消息由 Zenoh 传递。今天使用的路径如下。

```text
笔记本 ROS 2 节点（域 78，rmw_zenoh_cpp）
       ↕  logs/zenoh/session_112.json5
笔记本上的 Zenoh 路由 127.0.0.1:17447
       ↕  TCP，经实验室局域网
车端 Zenoh 路由 192.168.0.112:7447
       ↕
tb_112 的 Humble 驱动和传感器
```

### 3.1　H 窗口先查已有路由

在**笔记本宿主机**的另一个终端执行。

```bash
ss -ltn 'sport = :17447'
ss -nt 'dst 192.168.0.112 and dport = :7447'
```

- 看到本机 `127.0.0.1:17447` 为 `LISTEN`，且到 `192.168.0.112:7447` 为 `ESTAB`，先去第 4 步验证。硬件检查通过就复用这条路由。
- 本机 `17447` 空闲时，按 3.2 启动。只有表头代表没有匹配连接。
- 已经监听却没有 `ESTAB` 时，先检查车端驱动、IP 和网络。不要另开第二个占用相同端口的路由。

今天的 112 路由可能由旧容器 `comp0182-task1` 在后台提供。Linux host 网络允许新容器复用它。使用期间不要停止这个旧容器。只在需要时从 H 查看这次后台启动的日志。

```bash
sudo docker exec comp0182-task1 tail -n 15 /tmp/task1_zenoh_112.log
```

### 3.2　仅当尚无路由时启动 Z

新开一个容器窗口 Z，按照第 2 步进入 `/work/assignment1` 后运行。

```bash
./real zenoh-112
```

期望看到 `localhost:17447 -> 192.168.0.112:7447` 和 `Started Zenoh router`。保持 Z 开启，回 H 复查 3.1 的两个端口，再去 E。

**今天提供的工具如何用在这里**　课程包位于 `/opt/mas-zenoh-v1.0.0`。原版通过 `make run DISTRO=humble` 读取工具自己的 `.env`。本项目的 `./real zenoh-112` 直接调用包内的 `scripts/zenoh_router.sh`，显式指定 112 和本机备用端口 17447，避免占用其他会话使用的本机 7447。两种启动方式只选一种。本项目用 Z 窗口这条命令，不要再执行原版启动命令。

## 4　E 窗口检查车上数据

```bash
./real check-hardware
./real inspect
```

只有看到 `Ready: /tb_112/scan, /tb_112/odom, TF and Twist.` 才继续。它检查实时激光、里程计、局部坐标变换和速度命令接收端。此检查不发速度指令。

| inspect 的项目 | 现场判断 |
|---|---|
| odometry frames | 应包含 tb_112/odom 和 tb_112/base_footprint |
| /map | 0 份时去第 5 步启动定位。1 份时先看是否匹配本组地图及 AMCL。多于 1 份先排查重复启动 |
| /tb_112/camera/video_encoded | 需要一份本车相机数据源 |
| /tb_112/vision/observations | 0 或 1 决定第 6 步用哪个 RViz。多于 1 份时先协调 |
| /tb_112/cmd_vel | 未开遥控和导航时应为 0。若已有发布者，先查清控制权 |

**需要直接运行 ros2 命令时**，在 E 中逐行执行以下内容。以后换了新窗口跑 `ros2` 也要先执行前三行。只执行 `./real` 时不用手动 source。

```bash
source /opt/ros/humble/setup.bash
source ros2_ws/install/setup.bash
source .env.real.112
ros2 topic list --no-daemon --spin-time 5
```

确认能看到 `/tb_112/scan`、`/tb_112/odom`、`/tb_112/camera/video_encoded`。只有 `/rosout` 和 `/parameter_events` 时先去第 12 步排查。

## 5　A 窗口启动地图和定位

先在 E 查看 `./real inspect`。确认 `/map` 为 0，且场地分配给本组后，新开容器窗口 A 执行。

```bash
./real localise
```

保持 A 运行。地图服务器读取你扫描的地图，AMCL 根据里程计和激光估计车在地图上的位置。若出现 `Please set the initial pose`，直接继续第 6 步。若出现 `Aborting bringup`，先回看第一条错误，不要重复启动。

若已有一个地图发布者，核实它属于本组。在 E 按第 4 步加载环境后运行。

```bash
./real inspect
ros2 lifecycle get /map_server
ros2 lifecycle get /tb_112/amcl
```

应看到 `Live /map matches the selected physical map.`，两个节点均为 `active [3]`。这时复用当前定位，跳过新开 A。若旧地图与新图不同，先让启动者结束旧定位，再重新加载。

## 6　B 窗口打开 RViz，给 112 设置初始位姿

### 6.1　根据识别发布者数量选择一个窗口

先在 E 查看 `./real inspect` 的 `/tb_112/vision/observations`。已有合适的本机窗口时直接复用。否则新开容器窗口 B，从下面两条命令里选一条。

**没有识别发布者**。需要本机承担视觉，打开带相机插件的 RViz。

```bash
LIBGL_ALWAYS_SOFTWARE=1 ./real rviz
```

在左侧展开 CameraStream，把 Topic 设为 `/tb_112/camera/video_encoded`，勾选 Enable ArUco。确认 Task Config 指向本项目的 `config/real_mission.yaml`，画面持续更新。任务期间保留这个窗口。

**已有一个获准使用的识别发布者**。确认是 112 的本组画面，字典和标签对应本次实验，而且对方会保持它运行。只打开地图和定位。

```bash
LIBGL_ALWAYS_SOFTWARE=1 ./real rviz-map
```

今天现场已见到一个 `/rviz` 在发布识别结果，所以用了第二条命令。每次重来都要再查。只显示地图的窗口不处理图片。如果外部识别停止，先确认车已停稳，再按当前发布者数量恢复视觉。

### 6.2　初始位姿要在真实起点设置

1. 等场地空出，把 112 放到 TA 指定的起点 A，辨认车头朝向和附近墙角。车还在场外时不要猜位置。
2. 在 RViz 左侧把 Fixed Frame 保持为 `map`，确认能看到灰色地面和黑色墙壁。
3. 选择上方 **2D Pose Estimate**，在对应车底中心的位置按住鼠标左键，沿实际车头方向拖出箭头，松开。这个操作告诉 AMCL 当前位姿，不会给车发送行驶目标。
4. 等数秒。检查机器人朝向、多个墙角和激光点是否同时吻合。视角旋转不会改变地图坐标。若整体偏移或朝向反了，重新设置。

### 6.3　E 窗口核验位置与识别

```bash
timeout 8s ./real pose
./real check
```

第一条读地图到车体的坐标变换。取 Translation 的前两项和 RPY (radian) 第三项，即 [x, y, yaw]，单位为米、米、弧度。八秒后结束查询属于正常现象。应有连续、稳定的数值。

第二条要求看到 `PASS: three advancing image stamps`。这只证明三张有效图像的时间戳前进。起点没有牌时 `NO_MARKER` 可以正常。**真正读到哪块牌还需看 ID 和标签。** 未获得稳定定位或有效画面时，先停在这一步。

## 7　E 窗口准备记录起点、观察点和停车点

先核对字典和三个 ID 的含义，备份当前配置。

```bash
cat config/real_mission.yaml
mkdir -p logs
cp -n config/real_mission.yaml "logs/real_mission_$(date +%Y%m%d_%H%M%S).yaml"
./real status
```

当前默认字典为 `DICT_4X4_50`，7 为 banana，23 为 apple，42 为 strawberry。若 TA 更换 ID 含义，修改 `config/real_mission.yaml` 并更新实际承担识别的窗口。标牌在房间之间换位时不需要改房间到水果的映射，任务会重新读牌。

- 同一地图和场地、位姿已核实且显示 `7/7` 时，可直接去第 9 步。
- 首次采点时，确认车停稳在起点且激光贴墙，在 E 运行下面一行。

```bash
./real record-pose POINT=start
```

出现 `Saved start` 后检查数值。程序验证当前地图、里程计静止反馈和最新坐标变换，将位姿写入 `config/real_mission.yaml`。它只记录车辆当前位置。地图坐标原点、墙体图像或分辨率变化后，备份旧配置，并使用与新图匹配的新一组点。

## 8　C 窗口手动驾驶，E 窗口逐点记录

**本节会控制实车。** 确认 TA 允许移动、周围有足够空间、D 的 Nav2 已停止、没有其他人控制车辆。E 的 `./real inspect` 应显示速度发布者为 0。新开容器窗口 C 执行。

```bash
./real teleop
```

按 C 窗口显示的按键说明低速操作。在 C 按空格或 s 停车并目视确认完全静止后，才切到 E 采点。每次只执行当前位置对应的一条采点命令。不要把整张表的命令一次粘贴进去。

**在每个观察点先核实标记**。车头正对入口附近的单块标记。E 窗口已按第 4 步加载 ROS 环境后，执行以下命令。

```bash
./real check
timeout 8s ros2 topic echo /tb_112/vision/observations --once --field data
```

看 `status=LIVE`、`ids` 和 `labels`，确认只读到一个有效 ID，留一张画面截图或保存一份读数。若没有标记、同时出现多块或画面不清晰，在 TA 指导下调整角度并停车重试。停车点位于房间内部，必须与同一间的观察点至少相距 0.30 米。

| 行驶顺序 | 停车位置与检查 | 在 E 只执行当前一行 |
|---|---|---|
| 1 | 房间 1 入口，核实读牌 | `./real record-pose POINT=view1` |
| 2 | 房间 1 内，核实停车空间 | `./real record-pose POINT=goal1` |
| 3 | 房间 2 入口，核实读牌 | `./real record-pose POINT=view2` |
| 4 | 房间 2 内，核实停车空间 | `./real record-pose POINT=goal2` |
| 5 | 房间 3 入口，核实读牌 | `./real record-pose POINT=view3` |
| 6 | 房间 3 内，核实停车空间 | `./real record-pose POINT=goal3` |

每次看到 `Saved` 再去下一个点。若同一张图上的点确实量错，先备份，在该点重新停稳，使用例如 `./real record-pose POINT=view2 REPLACE=true`。该参数会覆盖这个点。

回到 E 执行。

```bash
./real status
cat config/real_mission.yaml
```

完整实验应为 `7/7`。记录满七点仍需确认可以进出各房间。若只做 Lab 9 的 A1 到 B1 检查，可在实测了 `start` 和 `view1` 后先转第 9 步，其他点稍后补齐。

## 9　回到起点，从遥控切到 Nav2

1. 在 TA 指导下返回指定起点。用键盘返回时先在 C 按空格停车，确认停止，再按 Ctrl+C 退出遥控。若搬动过车辆，在 B 重设 2D Pose Estimate。
2. 在 E 再执行 `./real inspect` 和 `timeout 8s ./real pose`。确认此时没有遥控速度发布者，实际位姿与 `start_pose` 相符，激光与墙壁重合。
3. 完整实验在 **E** 执行下面两行。按提示输入本轮指定的水果英文名，例如 `apple`，不要输入房间号。只做短检查时跳过这两行。

```bash
read -r -p '本轮目标水果 > ' FRUIT
./real verify-mission TARGET_FRUIT="$FRUIT"
```

该检查读取配置，不会移动机器人。若提示缺少点、目标不合法或地图发生变化，先解决问题。

4. 现场许可后，新开容器窗口 **D**，启动 Nav2。

```bash
./real nav
```

保持 A、B、Z 和视觉发布者运行。等 D 出现 `Managed nodes are active`。回 E 检查下列项目，直接运行 ros2 前确保已按第 4 步加载环境。

```bash
ros2 lifecycle get /controller_server
ros2 lifecycle get /bt_navigator
ros2 action list | grep navigate_to_pose
./real before-mission
./real check
```

应看到两个 `active [3]`、动作 `/navigate_to_pose`、启动检查和视觉检查通过。此时导航会有一个速度发布者。不要再开 C，也不要在 RViz 同时发送目标。

## 10　E 窗口执行，短检查和完整任务二选一

**以下两种命令都会让实车移动。** 确认现场已获准、有人观察并能随时停机。正式实验前开始录像。任务运行中保留定位、导航、识别和 Zenoh 窗口。

### 10.1　Lab 9 单车短检查

```bash
./real first-room
```

从已核实的 A1 前往第一观察点 B1，停车读第一块牌。看到 `PASS: first room sign confirmed` 并确认车辆停止。短检查不进停车区，不计入完整任务成功率。**不能从 B1 直接接着运行完整任务**，按第 11 步返回起点。

### 10.2　正式的 Task 1

在完成第 9 步的同一个 E 窗口确认目标。换过窗口时重新执行第 9 步的水果输入和验证。

```bash
echo "$FRUIT"
```

确认显示的水果正确，再执行一次。

```bash
./real mission TARGET_FRUIT="$FRUIT"
```

依次观察并记录以下结果。

1. 控制台打印 `Trial: logs/REAL/...`，记下本次目录。程序确认相机、停车状态和起点。
2. 在三个入口依次看到 `Verified map pose` 和各房间 ID、标签。即使第一块牌就符合，也要读完另外两块。
3. 每次 Nav2 成功后还会检查实际位置和朝向，任务验收上限为 0.25 m、0.35 rad。里程计连续满足静止条件至少 0.5 秒后，才接受新拍的三帧一致标记。三帧时间戳需严格递增。
4. 唯一匹配后应出现 `Parking in room_X`，最后看到 `PASS: parked in Room X`。核实实际车辆进入正确房间且完全停稳，再结束录像。

等待相机默认最多 60 秒，每站读牌窗口 10 秒，单个导航动作等待上限 180 秒。读数不可靠、重复或无法唯一选房时保留失败记录。已接受的动作超时时程序会尝试取消。若取消、定位或停车状态不明，立即执行现场停机流程，确认车已停再查原因。

## 11　保存证据、复跑与收尾

### 11.1　E 导出实验记录

```bash
./real report
cat logs/REAL/summary.json
cat logs/REAL/trials.csv
cat logs/REAL/stops.csv
ls -1dt logs/REAL/*/
```

在笔记本项目目录 `LAB/assignment1/logs/REAL/` 打开与本轮 Trial 对应的目录。截图、外部录像请自行保存，程序不会自动录视频。

| 文件 | 核对内容 |
|---|---|
| 每轮的 `report.json` | 目标、三站读数、每站三帧时间戳、最终选择、是否停稳、失败原因 |
| 每轮的 `trajectory.csv` 和 `trajectory.svg` | 实际地图位姿与轨迹。A 为起点，1、2、3 为观察点，P 为停车点。SVG 由 report 生成 |
| `trials.csv`、`stops.csv` | 每轮一行和每一站一行。记录实际姿态、误差、ID 及标签 |
| `summary.json` | 完整任务尝试数、成功率和成功轮次平均耗时。短检查另列，未完成的完整任务也计入分母 |

每次另记日期、目标、三块牌的真实布局、最终实际房间、视频文件名和异常。将 `outcome=COMPLETE`、`stop_confirmed=true` 与实车画面核对。`duration_s` 包括程序等待相机的时间，不包括启动服务。配置检查在建立 Trial 前失败时，另记原因。

### 11.2　再跑一轮

1. 确认上次动作结束、车已完全停止。需手动返回时，在 D 按 Ctrl+C 结束 Nav2，等 E 的 `./real inspect` 显示速度发布者为 0，再在 C 启动遥控。
2. 在 TA 指导下回到起点。停车并退出 C。搬动过车时重设初始位姿。地图、定位、视觉和路由正常时可保留。
3. 同一地图、场地及点位仍有效时复用七点。若只更换了牌的位置，记录新布局，任务会重新看牌。每轮从第 9 步重新输入目标。
4. 若短检查后还要补点，先停止 D，再回第 8 步。不要用旧目标直接再发一次任务。

### 11.3　当天结束

- 先按现场要求确认停车，结束任务或键盘控制并导出记录，再关闭自己启动的 D、B、A。前台命令通常用 Ctrl+C，图形窗口也可正常关闭。
- 最后关闭自己启动的 Z。复用其他窗口或容器的路由时，先确认没有人还在用。不要为了关闭 Z 就停止整个旧容器。
- 由你在 R 启动且 TA 同意关闭的 `make tb-humble`，在 R 按 Ctrl+C，等待驱动退出后输入 `exit`。TA 启动的驱动留给 TA 管理。
- 容器窗口输入 `exit` 只退出当前 shell。仅当整个容器无人使用时，才可在笔记本执行 `sudo docker stop comp0182-assignment1`。下次仍用 `./docker.sh`。

## 12　现场故障速查

| 现象 | 先检查什么 |
|---|---|
| 找不到 `~/turtlebot3` | 看提示符。笔记本的 `~` 是 /home/canaan，SSH 成功后才是 /home/ubuntu。先做 1.1 |
| 终端出现单独的 `>` | 可能留有反斜线或未闭合的引号。在没有运行前台服务的这个窗口按 Ctrl+C，重新复制完整一行 |
| TCP refused，或只有两个系统话题 | 确认车端 7447 在监听，再查本机 17447 和到车端的 ESTAB。回 E 执行第 4 步的三行 source，核对域 78、车名、会话文件 |
| `Ready` 但没有地图 | 驱动和定位分开启动。检查 `./real inspect` 的 /map 发布数和 A 的日志 |
| `Please set the initial pose` | AMCL 正在等初始估计。保留 A，车入场后按第 6 步操作 |
| `Frame [map] does not exist` 或 `base_scan ... queue is full` | 地图图像和 TF 坐标链是两件事。先看下面两段变换，不要先调大队列 |
| `Package [turtlebot3_description] does not exist` | 缺电脑端模型包。该包已安装，项目的 `./docker.sh build` 已包含它。下面给出新容器缺包时的修复 |
| GLSL 报错或 RViz 闪退 | 若地图和激光已正常显示，先检查定位。若空白或程序退出，车辆停稳后仅重开 B，使用第 6 步的软件渲染命令，并重新检查相机 |
| `Invalid MIT-MAGIC-COOKIE-1` | 检查宿主机 DISPLAY 与本容器挂载的 Xauthority 是否仍属于当前桌面会话。不需要重启树莓派 |
| 相机有画面但读不到牌 | 检查 Enable ArUco、编码视频话题和字典，核对识别发布者恰好一个。NO_MARKER 只表示当前画面没读到牌 |
| `Map changed`、墙格或未知格 | 核对 YAML、PGM、实时地图、起点和朝向。换图后保存旧记录并重新采点，不要只删地图指纹继续用旧坐标 |
| `before-mission` 提示重复节点或速度发布者 | 结束本组重复的进程，确认遥控退出，检查 D 已激活。不要绕过检查或关闭其他人的节点 |

**仅验证地图文件**　在 E 运行下面一行。程序会在本地测试域 104 临时加载地图，逐格核对后退出。实机仍需 A 持续发布地图。

```bash
make check-map
```

**分段检查 TF**　在 E 按第 4 步加载环境后逐行运行。

```bash
timeout 8s ros2 run tf2_ros tf2_echo tb_112/odom tb_112/base_scan
timeout 8s ros2 run tf2_ros tf2_echo map tb_112/base_footprint
```

第一条持续有数值而第二条一直等 map，优先查 AMCL 和初始位姿。两条都没有数值时先查第 3、4 步。刚开始等待几秒很常见。只有位姿稳定、激光贴墙后才记录坐标。

**仅当新容器缺少模型时**，在笔记本的 assignment1 容器中执行，然后重新打开 B。

```bash
apt-get install -y --no-install-recommends ros-humble-turtlebot3-description
```

## 附录　没有实车时复现仿真

在全新的容器终端里使用仿真默认环境，不要加载 `.env.real.112`。

```bash
make check-offline
make sim-test TARGET_FRUIT=strawberry
make report
```

`sim-test` 在本地域 103 启动 Gazebo、AMCL、Nav2 和 Python ArUco 识别，结束后关闭本轮服务。等待整轮结束再换成 apple 或 banana。结果在 `logs/SIM`，服务日志在 `logs/gazebo`。仿真只使用 `maps/arena.yaml` 与 `config/sim_mission.yaml`。

如需按课程手动观察仿真，在五个独立容器终端按顺序执行。A 运行 `make sim`，B 运行 `make localise`，C 运行 `make nav`，D 运行 `LIBGL_ALWAYS_SOFTWARE=1 make rviz`。在 D 选择 `/tb_37/camera/video_encoded` 并勾选 Enable ArUco。在 E 运行 `make check`，核对起点后运行 `make mission TARGET_FRUIT=strawberry`。结束后依次关闭本次启动的服务。

## 对照文件

- 车端启动说明在树莓派 `~/turtlebot3/README.md`。Zenoh 工具说明在电脑容器 `/opt/mas-zenoh-v1.0.0/README.md`。
- 本项目的 `real`、`Makefile`、`scripts/setup_112.sh` 决定实际运行的命令与端口。不要照搬旧 Group 的启动方式。
- [Lab 7 的单车搜索要求](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/7/README.md) 和 [Lab 9 的实机检查](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/9/README.md) 可用于对照任务和记录。

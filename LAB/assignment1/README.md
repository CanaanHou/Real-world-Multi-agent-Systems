# Assignment 1 · Task 1 单车目标搜索

本目录在独立版 Lab 7 工作区基础上整理，保留自己的 A*、ArUco 检测、导航和任务代码。只使用一辆 TurtleBot3。课程中的 Lab 7 Task 2 指自动搜索练习，也属于这里的单车任务。[实机操作手册](INSTRUCTION.md) · [纯文本版](TASK1_STEP_BY_STEP.txt)

首次连接请从手册第 1 步开始，按车端 bringup、电脑 Docker、Zenoh、定位、采点和任务执行的顺序操作。TA 已启动 Humble 时跳过重复启动。

## 当前现场入口

在电脑上运行以下两行。本机已建立 `comp0182-assignment1` 和独立的构建卷，工作目录为 `/work/assignment1`。首次在同一环境重建时先执行 `./docker.sh build`，需要电脑上已有的 `comp0182-task1` 课程镜像与 X11 授权。

```bash
cd "$HOME/桌面/Real-world-Multi-agent-Systems/LAB/assignment1"
./docker.sh
```

在容器中运行。默认 `make` 使用仿真环境，`./real` 加载 `.env.real.112`，连接本机 Zenoh 端口 17447，实车为 tb_112，域 78。若本机 17447 尚无路由，按手册第 3 步在单独的容器终端运行 `./real zenoh-112` 并保持开启。

```bash
./real status
./real check-hardware
./real inspect
```

- 若地图发布者为 0，确认场地和本车归属后，单独开一个容器终端运行 `./real localise`，保持它运行。
- 已有本组授权的相机识别源时，另一窗口运行 `./real rviz-map`。没有识别源时运行 `./real rviz` 并选择 `/tb_112/camera/video_encoded`。控制车前确认只有一个识别源。
- 在 RViz 选择 2D Pose Estimate，核实车头和激光位置。按手册采集起点、三个入口观察点、三个房内停车点。完成七个点后再验收完整任务。实机运行需现场确认和停机准备。
- 实机地图为 [my_arena.yaml](maps/my_arena.yaml) 与 [my_arena.pgm](maps/my_arena.pgm)。YAML 只修正了图片名称，原图未改变。采点前必须有实时地图，程序会逐格比对，且保存地图指纹。

## 课程内容与代码

| 课程依据 | 项目实现 |
| --- | --- |
| [课程总览](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/README.md) | 从指定起点访问三个入口，读完三块牌后再驶入本轮目标房间 |
| [Lab 5](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/5/README.md) | [地图读取和坐标转换](scripts/occupancy.py)、[AMCL 定位](launch/amcl.launch.py)，实际位置取自 map 到本车 base_footprint 的 TF |
| [Lab 6](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/6/README.md) | [四邻域 A*](exercises/planner.py) 搜索 Nav2 实时代价图，优先最少步数，平局时比较累计代价。代价 253–255 禁行 |
| [Lab 7](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/7/README.md) | [Python 检测器](exercises/aruco_reader.py) 用于自动 Gazebo 测试。实机用课程 RViz CameraStream。两者向同一格式的[读牌器](packages/mission/mission/marker_reader.py)提供带时间戳的观测 |
| [Lab 9 单车检查](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/9/README.md) | [任务控制](exercises/autonomous_search.py) 支持 first-room 和完整 mission。使用自己地图的实测位姿，不套用课程参考图坐标 |
| [报告指南](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/REPORT_GUIDE.md) | [自动记录](packages/mission/mission/trial.py) 和 [汇总](scripts/report.py) 保存读牌、轨迹、时间及成功次数。实机视频与目标房间人工核验另行记录 |

每次导航成功后复核位置和方向。默认任务验收误差上限 0.25 m 和 0.35 rad，Nav2 自身的目标容差另见 [nav_tuning.yaml](config/nav_tuning.yaml)。里程计连续满足静止条件至少 0.5 秒后才读取标记。三帧必须来自停车之后、时间递增且 ID 与标签一致。无法确认或目标不唯一时中止，收到新摆放后可重新识别。

## 测试和复现

```bash
make check-offline
make check-map
make sim-test TARGET_FRUIT=strawberry
make report
```

`check-map` 在本机测试域临时加载实机图。仿真跑课程场景，使用独立的 `maps/arena.yaml`。两者的位姿不可互换。可将水果改为 apple 或 banana。终端只运行一次 sim-test，结束后再启动下一轮。

## 已复核的 Gazebo 记录

三轮使用同一布局，入口顺序为 42 草莓、23 苹果、7 香蕉。每轮选择不同的目标，均读完全部标记并在相应房内停车。表中时间为任务节点记录的墙钟时间，含等待相机，不含服务启动。

| 目标 | 最终停车 | 耗时（秒） | 轨迹点 | 证据 |
| --- | --- | ---: | ---: | --- |
| strawberry | room_1 | 102.944 | 491 | [轨迹](results/SIM/20261214T145730_439792Z/trajectory.svg) · [日志](results/SIM/20261214T145730_439792Z/report.json) |
| apple | room_2 | 88.501 | 432 | [轨迹](results/SIM/20261214T145954_747561Z/trajectory.svg) · [日志](results/SIM/20261214T145954_747561Z/report.json) |
| banana | room_3 | 85.939 | 417 | [轨迹](results/SIM/20261214T150135_605490Z/trajectory.svg) · [日志](results/SIM/20261214T150135_605490Z/report.json) |

[逐站数据](results/SIM/stops.csv) · [逐轮数据](results/SIM/trials.csv) · [三轮汇总](results/SIM/summary.json)

以上是仿真样本，无法据此推断实车成功率。同一目标只有一次运行，时间差包含路线长度差异。原始测试快照保存在 results/SIM，后续运行写入 logs/SIM 或 logs/REAL，执行 `make report` 或 `./real report` 更新各自的汇总。实机 [real_mission.yaml](config/real_mission.yaml) 等待现场实测。

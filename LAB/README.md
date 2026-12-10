# COMP0182 最终作业：任务要求与完成路线

核对日期：2026-12-10。官方课程：[COMP0182-Labs-26-27](https://github.com/adelibasi/COMP0182-Labs-26-27)。

本项目的 creative 方向确定为：**比较 Conflict-Based Search（CBS）与优先级规划（Prioritized Planning，PP），研究优先级顺序对规划结果和实际执行的影响。** 主线使用两台机器人。

当前本目录建立的是实施计划，尚未导入课程代码或验证运行结果。下面的待办表示需要在本项目中核实，不代表小组此前尚未完成。官方要求与本项目建议分别标注；课程后续通知优先。

## 1. 官方任务与提交要求

### 1.1 两个基础任务

| 项目 | 需要完成的行为 | 应保留的证据 |
| --- | --- | --- |
| Task 1：单机器人目标搜索 | 从指定起点出发，按顺序访问三个房间的观察点，读取所有 ArUco 标记，再进入指定水果所在的房间并停止 | 每个房间的读数、目标选择、实际轨迹、耗时、多次运行成功率、视频 |
| Task 2：多机器人路径规划 | 两台或更多机器人无碰撞地完成位置交换，使用 CBS 或其他 MAPF 算法，并实际执行协调与等待 | 联合计划、实际轨迹、等待过程、完成时间、最小间距、成功率、视频 |
| Additional creativity | 超出基础任务的扩展；本项目选择 CBS 与 PP 的对比 | 方法依据、控制变量、实验数据、图表及局限分析 |

来源：[课程总览](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/README.md)、[Lab 7](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/7/README.md)、[Lab 9](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/9/README.md)。

Task 1 的标记位置和目标水果可能改变，不能写死“某房间对应某水果”。按 Lab 7，导航到观察点后应核实位置与朝向，再取得三帧新鲜、一致的读数；读完三个房间后选择唯一匹配的目标房间。

Task 2 的实机场景是 S1/S2 对角交换。Lab 9 的基础里程碑包括：CBS 计划通过检查、仿真执行并保留等待、仿真延迟测试，以及实机运行。仿真或浏览器回放不能代替实机结果。

### 1.2 报告与评分

| 项目 | 官方要求 |
| --- | --- |
| 截止时间 | **2026 年 12 月 17 日（周四）16:00**，challenge show 当天；按课程当地时间（英国时间）安排 |
| 报告 | 每人独立提交 PDF，最多 **8 页 A4** |
| 建议词数 | 约 3,000 words 以内；参考文献、表格、图注和致谢不计入该词数指南，8 页是硬限制 |
| 视频 | 单独提交 ZIP；清晰命名，并在报告相应结果处引用文件名 |
| 分值 | Clarity and structure：10；Task 1：15；Task 2：15；Additional creativity：10；共 50 分 |
| 个人贡献 | 可使用小组共享实验与数据，但必须说明个人贡献；分析、讨论和写作需独立完成 |
| 代码理解 | 使用 AI 辅助代码后，仍需能解释代码行为与方法选择 |

报告需要分别呈现 Task 1 和 Task 2。指南明确将“比较 CBS 与另一种算法”列为 creativity 例子；具体分数取决于实现、证据和分析。

来源：[REPORT_GUIDE.md](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/REPORT_GUIDE.md)。

## 2. 本项目确定的范围

研究问题：**在相同交换任务中，PP 相比 CBS 在计算耗时、成功率和计划代价上有什么取舍？改变优先级顺序是否改变结果？这些差异能否在机器人执行中观察到？**

必做的三种配置：

| 配置 | 规划方式 | 用途 |
| --- | --- | --- |
| CBS | 使用课程完成的冲突树搜索与时空 A* | 基线 |
| PP-AB | 先规划 A、预留 A 的轨迹，再规划 B | 固定顺序一 |
| PP-BA | 先规划 B、预留 B 的轨迹，再规划 A | 固定顺序二 |

优先级决定规划顺序；执行时机器人仍可以同时运动。不能把 PP 简化成“让 A 完成全部任务后，才开始考虑 B”。

本次先完成普通、集中式、固定优先级 PP。动态重规划、分布式 PP、学习优先级和增加第三台机器人列为后续工作。若核心结果完整且时间充足，可单独增加“失败后换序重试”配置，并统计所有尝试的总耗时。

预期检验的是取舍，不预设 PP 一定更快或 CBS 的实机时间一定更短。经典固定顺序 PP 不完备，也不保证全局最优；CBS 文献中的最优性针对其规划模型与代价，不能直接推导成实机耗时最优。文献依据见第 7 节。

## 3. 逐步完成

### Step 0：盘点已有成果，建立环境与记录

- [ ] 核实小组已有的 Task 1、CBS、执行器、地图、实机视频和日志，把已验证的内容记录下来。
- [ ] 确认课程 miniPC 上的 Ubuntu 22.04、ROS 2 Humble、TurtleBot3 Burger 环境。
- [ ] 获取课程代码，记录使用的 Git commit；已有课程目录就继续使用，不重复建立工作区。
- [ ] 预约至少两个 arena 时段：一个用于调试，一个用于录制正式结果。

下面是 **Ubuntu/Bash 命令**，不在当前 Windows PowerShell 中直接运行。只有尚未取得课程代码时才克隆：

```bash
git clone https://github.com/adelibasi/COMP0182-Labs-26-27.git
cd COMP0182-Labs-26-27/8
```

在课程的 `8/` 目录中，按 [Lab 8](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/8/README.md) 配置 `.env`，使用分配的仿真 domain，并保留 `ROS_LOCALHOST_ONLY=1`、`USE_SIM_TIME=true`、`GUI=false`、`CAMERA=false`。按官方流程完成依赖准备和构建：

```bash
make help
make setup
make build
```

**产物与验收：** 可用的课程工作区、版本记录、已有成果清单和 arena 预约。Lab 9 继续使用 `8/`，不新建 ROS 工作区。

### Step 1：确认 Task 1 能完成，并保留基础分证据

已有完整结果时，只补缺失证据；否则按 Lab 6、Lab 7 完成：

- [ ] 完成单机器人规划、导航、ArUco 检测和自主任务逻辑。
- [ ] 核实每个观察点的地图坐标、朝向和房间内停车点。
- [ ] 按 Room 1 → Room 2 → Room 3 读取标记，验证三帧一致读数后选房间。
- [ ] 在仿真中调换标记和目标水果，确认没有硬编码映射。
- [ ] 实机运行并记录成功与失败、耗时、读数、最终选择和视频。

**产物与验收：** Task 1 的配置、读数日志、结果表和实机视频；能解释“导航成功”与“读标成功”如何分别判断。完成这一步不需要扩展成未知地图的 blind search。

### Step 2：完成并验证 CBS 基线

按 Lab 8 的 A–E 顺序完成，测试通过后再进入下一项：

| 顺序 | 修改位置 | 检查内容／官方命令 |
| --- | --- | --- |
| A | `exercises/space_time_astar.py` | 时空搜索、等待、未来约束；`make check PART=space_time` |
| B | `exercises/conflicts.py` | vertex、swap、crossing、clearance；`TEST_CLEARANCE=1 make check PART=detect` |
| C | `exercises/conflicts.py` | 将冲突分成两个独立约束分支；`TEST_CLEARANCE=1 make check PART=split` |
| D | `exercises/cbs.py` | 根节点与单机器人重规划；`python3 -m unittest tests.test_cbs.ReplanTests` |
| E | `exercises/cbs.py` | 按代价搜索冲突树；`TEST_CLEARANCE=1 make check` |

随后生成并检查联合计划：

```bash
make plan
xdg-open results/schedule.html
```

**产物与验收：** 全部课程测试通过，`results/schedule.json` 与回放生成，路径通过 footprint 检查，能指出冲突如何被等待或改道解决。保存基线结果，后续 PP 输出使用不同文件名。

### Step 3：加入 PP，复用同一个低层规划器与验证器

建议新增 `exercises/prioritized.py`；这是待实现文件名，不是课程现有接口。

实现顺序：

1. 输入与 CBS 相同的地图、起终点、动作规则、安全间距和时空 A*。
2. 输入显式优先级顺序，例如 `[A, B]`。
3. 为第一个机器人寻找路径，将其占用写入预留表。
4. 为后续机器人生成相应的禁止占用／禁止移动约束，再调用同一个时空 A*。
5. 找不到路径或达到搜索上限时，保留明确状态与原因。
6. 返回与 CBS 相同格式的 schedule，交给独立验证器检查。

预留与验证必须覆盖：

- 同一时间步的同格占用（vertex conflict）。
- 同一步沿同一条边反向交换（edge swap）。
- 相反对角线等移动过程中的相交（cross conflict）。
- 移动与等待期间的 footprint／最小中心间距，包括 step 0。
- 高优先级机器人到达后继续占据终点。
- 低优先级机器人到达终点后，与高优先级机器人未来经过该处的轨迹仍不冲突。

课程允许的动作、对角线规则和约束的 arrival-step 含义要保持一致。规划阶段就应排除上述冲突；仅在最后发现冲突并拒绝输出，会漏掉本来可以通过等待或绕路得到的方案。有限搜索范围内，要覆盖所需时间步，并对终点持续占据作显式处理。

建议新增 `tests/test_prioritized.py`，至少验证：无冲突、必须等待、反向交换、对角相交、中心不重合但间距不足、终点阻塞、未来终点冲突，以及两种顺序可能产生不同结果。通过另一顺序或 CBS 求解来核实顺序敏感案例。

**产物与验收：** PP-AB 与 PP-BA 均能输出经过统一验证的计划，或明确的失败状态；不会返回有冲突的 schedule，不会自动换序后只报告成功结果。

### Step 4：先做离线规划实验

先固定场景，不运行 Gazebo，快速检查实现与实验设计。建议至少准备：

| 场景 | 设计目的 |
| --- | --- |
| S0：互不干扰的路线 | 基础正确性和计时基线 |
| S1：课程默认交换 | 对应作业核心任务 |
| S2：不对称的门口／通道冲突 | 观察优先级对等待和代价的影响 |
| S3：经验证的顺序敏感小地图 | 展示固定顺序的局限；若暂未构造成功，保留实际结果，不编造差异 |

对每个场景运行 CBS、PP-AB、PP-BA，保持以下条件一致：地图、起终点、低层 A*、动作集、代价、安全间距、硬件、超时和低层搜索范围。不同算法的节点计数含义可能不同，单独注明各自上限。

建议计时使用单调高精度时钟，只包含规划与必要预留处理，排除启动、绘图和文件写入；独立验证单独记录。两机器人耗时可能很短，预热后重复计时并报告中位数。重复次数属于本项目实验设计，不是课程硬性要求。

状态至少分开记录：`success`、固定顺序在既定范围内未找到路径、`timeout`、`node_limit`、`invalid_plan`。达到时间／步数／节点上限不能写成“问题无解”；PP 固定顺序失败也不能推出另一顺序或 CBS 必然失败。

**产物与验收：** 场景配置、原始数据表和第一版对比图；每条成功记录均通过相同验证器。若算法是确定性的，同一输入重复计时不增加成功率样本数；规划成功率按不同问题实例统计。

### Step 5：使用统一执行器完成仿真与延迟测试

建议新增 `scripts/execute_schedule.py`，让三种规划配置输出的 schedule 都走同一套执行逻辑。课程 `scripts/dispatch.py` 提供 action、TF、反馈和取消示例，不是完整 schedule 执行器。

在 `8/` 使用官方 `load_case()`、`read_schedule()` 和 `case.grid.cell_to_map()` 取得计划起点的地图坐标，再填写 `config/extension_robots.yaml`。不要混用 0.5 m 教学规划格与 0.05 m 地图像素；heading 需另行设置。转换示例见 [Lab 8 的仿真扩展](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/8/README.md#optional-extension--from-planning-to-robot-movement)。

仿真、定位、导航和 RViz 在四个终端使用同一份机器人配置：

```bash
make sim ROBOTS=config/extension_robots.yaml
make localise ROBOTS=config/extension_robots.yaml
make nav ROBOTS=config/extension_robots.yaml
make rviz ROBOTS=config/extension_robots.yaml
```

上面四行分别在独立终端运行，依官方 readiness 信号依次启动。直接执行 Python／ROS 命令的新终端要加载 ROS、`.env` 和构建后的 workspace。

先实现 Lab 9 建议的逐步同步：所有机器人完成逻辑步 `k` 后，才进入 `k+1`。同时要做到：

- [ ] 用 action 结果与 map-frame 实测位置确认到达，按执行需求检查朝向与停止状态。
- [ ] 保留 schedule 中重复格表示的等待；不能把完整路径一次发给 Nav2 后就认为等待已执行。
- [ ] 不把逻辑一步写成固定若干秒；速度与通信延迟会改变实际耗时。
- [ ] 检查同一步内的移动过程、通道清空和实际间距；步末同步本身不能保证步内安全。
- [ ] 对数据过期、导航失败、超时和间距不足停止推进，取消目标并确认停止。
- [ ] 对需要额外清空确认的动作采用一致的保守放行规则；若规则改变了执行时序，记录偏差并重新检查安全。
- [ ] 正常条件与某机器人延迟条件都运行，三种规划配置使用相同延迟位置与执行规则。

`make run` 执行的是课程预设示例路线，不能用来证明自己的 CBS／PP schedule 已被执行。

**产物与验收：** 正常与延迟仿真视频、TF／action 日志、实际轨迹及结果表；机器人正确等待，反馈异常时停止。延迟处理是 Lab 9 的基础里程碑，本项目 creativity 的重点仍是算法对比。

### Step 6：迁移到真实机器人并采集结果

- [ ] 由 demonstrator 确认分配的机器人、共享 ROS domain、唯一 namespace、实机地图、起终点与停止方式后再移动。这是课程实机流程要求。
- [ ] 按 Lab 9 先做单机器人 A1 → B1 并读取标记的检查。
- [ ] 使用实机配置与 `USE_SIM_TIME=false`；通过共享 map-frame 定位检查。
- [ ] 使用实际位置和 costmap 重新规划 S1/S2 交换，不复用 SIM 地图或 schedule。
- [ ] 参考 `scripts/ros_planning_inputs.py`、`scripts/plan_native.py` 保留精确的规划输入。
- [ ] 先验证 CBS 基线，再执行通过同样检查的 PP-AB、PP-BA；统一速度、控制参数、起点容差与执行规则。
- [ ] 每种可执行配置建议重复 3–5 次，轮换执行顺序并记录电量等条件；次数是项目建议。
- [ ] 保留全部失败与中断，不覆盖已有日志和视频。

实机参考坐标只适用于课程对应的 physical map；使用自建地图时重新记录坐标。实机注入延迟需另获现场批准，先在仿真完成该测试。

**产物与验收：** Task 1 与 Task 2 的实机证据；三种配置的可比数据。如果 PP 未能完成实机测试，报告明确区分离线、仿真与实机结论，不以仿真替代实机。

### Step 7：汇总、分析并完成个人报告

- [ ] 将 Task 1、Task 2、creative 的证据对应到具体表格、图和视频。
- [ ] 对比计划与实际轨迹，解释 Nav2 跟踪、定位误差、等待和控制速度造成的差异。
- [ ] 分析 PP 两种顺序、失败案例、CBS 与 PP 的计算／代价取舍；结果相同也照实报告。
- [ ] 区分离散模型的理论性质与有限资源下本次实现的实际表现。
- [ ] 按课程指南组织 Introduction、Methods、Results: Task 1、Results: Task 2、Conclusion、Acknowledgments、References。
- [ ] 为每项关键方法提供相关文献，说明个人贡献，并能解释所有关键代码。
- [ ] 检查 PDF 不超过 8 页；视频 ZIP 内的每个文件在报告里都有对应引用。

**产物与验收：** 可提交的个人 PDF、视频 ZIP，以及足以追溯主要结论的原始记录。

## 4. 评价指标与记录方式

| 层面 | 指标 | 定义 |
| --- | --- | --- |
| 离线规划 | Planning time | 生成联合计划所用时间，注明计时边界与单位 |
| 离线规划 | Planning success rate | 固定问题集内产生有效联合计划的比例，附失败原因分类 |
| 离线规划 | Sum of costs | 所有机器人最终到达前的移动与等待步数之和；之后停车不再累加 |
| 离线规划 | Discrete makespan | 最晚最终到达的逻辑时间步 |
| 仿真／实机 | Completion time | 从统一开始执行时刻到全部机器人到达并停止的实际时间；与规划耗时分开 |
| 仿真／实机 | Minimum separation | 时间对齐的共同 map-frame 轨迹间最小中心距离，单位 m；注明采样频率与所需阈值 |
| 仿真／实机 | Execution success rate | 全部到达且无碰撞、无已记录的间距违例的运行次数／全部尝试次数 |

离散 makespan 不能直接换算成实机秒数。采样轨迹测得的最小间距是测量估计，不证明采样间隔内绝对安全。只对成功运行统计完成时间时，必须同时给出失败数量与超时条件。

建议每次运行至少保留：`run_id`、日期、代码版本、SIM/REAL、场景、算法、优先级、配置／地图、搜索上限、规划状态与耗时、SoC、离散 makespan、执行状态与耗时、最小间距、失败原因、日志与视频文件名。不适用的字段留空并注明，不填成 0。

建议图表：规划耗时与 SoC 对比、两种 PP 顺序结果、计划与实际轨迹、机器人间距随时间变化，以及包含失败的总结果表。

## 5. 待建立的代码与结果结构

下面是建议结构，新增文件与命令尚未实现；现有课程文件按其原目录保留。

```text
LAB/
├── README.md
└── COMP0182-Labs-26-27/
    ├── 7/                         # Task 1 的课程工作区
    └── 8/                         # CBS、PP、统一执行与实验
        ├── exercises/
        │   ├── space_time_astar.py # 课程已有：共享低层规划器
        │   ├── conflicts.py        # 课程已有：统一冲突规则
        │   ├── cbs.py              # 课程已有：CBS 基线
        │   └── prioritized.py      # 拟新增：固定顺序 PP
        ├── scripts/
        │   ├── compare_planners.py # 拟新增：统一场景与离线记录
        │   └── execute_schedule.py # 拟新增：共享执行器
        ├── tests/
        │   └── test_prioritized.py # 拟新增：PP 行为测试
        ├── config/
        │   └── comparison/         # 拟新增：冻结的实验场景与参数
        └── results/
            ├── schedules/         # 按算法、场景分别保存
            ├── logs/
            ├── figures/
            └── videos/
```

## 6. 建议排期与完成清单

排期按 2026-12-10 至 12-17 安排，可根据已完成内容前移；预约 arena 从第一天开始进行。

| 日期 | 重点产物 |
| --- | --- |
| 12 月 10 日 | 盘点代码与 Task 1 证据、准备环境、预约场地 |
| 12 月 11 日 | CBS 全部检查通过，保存基线计划 |
| 12 月 12 日 | PP-AB／PP-BA 与必要行为测试 |
| 12 月 13 日 | 离线实验；统一执行器与正常仿真 |
| 12 月 14 日 | 延迟仿真、第一轮实机调试、初版图表 |
| 12 月 15–16 日 | 正式实机重复实验、视频、数据分析和个人报告 |
| 12 月 17 日 | Challenge show、最终检查，16:00 前提交 |

- [ ] Task 1 实机结果完整，标记位置变化后仍能完成。
- [ ] CBS 基线与 PP 两种固定顺序均实现并经过统一验证。
- [ ] 计划的等待在统一执行器中保留，延迟测试有记录。
- [ ] 规划与执行分开评价，失败原因与全部尝试保留。
- [ ] Task 2 有实机交换证据，creative 结论的实验范围写清楚。
- [ ] 图表、日志、视频可对应，个人贡献与参考文献完整。
- [ ] PDF 和 ZIP 满足课程格式并按时提交。

## 7. 参考资料与阅读顺序

官方要求优先查：[课程总览](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/README.md)、[报告指南](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/REPORT_GUIDE.md)、[Lab 7](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/7/README.md)、[Lab 8](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/8/README.md)、[Lab 9](https://github.com/adelibasi/COMP0182-Labs-26-27/blob/main/9/README.md)。

| 阅读顺序 | 原始论文 | 用于本项目的内容 |
| --- | --- | --- |
| 1 | David Silver (2005), [Cooperative Pathfinding](https://ocs.aaai.org/Papers/AIIDE/2005/AIIDE05-020.pdf) | 时空 A*、等待动作与预留表；作为 PP 实现依据 |
| 2 | Čáp et al. (2015), [Prioritized Planning Algorithms for Trajectory Coordination of Multiple Mobile Robots](https://doi.org/10.1109/TASE.2015.2445780)；[2014 年开放预印本](https://arxiv.org/abs/1409.2399) | 经典 PP 的不完备性与改进方向；用于局限分析。明确区分所实现的普通 PP 与论文中的改进版本 |
| 3 | Sharon et al. (2015), [Conflict-based Search for Optimal Multi-agent Pathfinding](https://doi.org/10.1016/j.artint.2014.11.006)；[作者公开稿](https://tzin.bgu.ac.il/~felner/2015/CBSjur.pdf) | CBS 两层搜索、代价与理论性质；用于解释基线 |
| 4 | Stern et al. (2019), [Multi-Agent Pathfinding: Definitions, Variants, and Benchmarks](https://arxiv.org/abs/1906.08291) | 统一冲突模型、终点占用假设、makespan 与 sum of costs 等术语 |

阅读时分别记录“论文假设、核心方法、理论结论、我们的实现、我们的证据”。引用支撑具体论点；项目结论由本次实验决定。

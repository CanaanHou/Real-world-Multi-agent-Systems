ifdef ENV_FILE
include $(ENV_FILE)
else
-include .env
endif

# record caller origins before assigning defaults
$(foreach name,ROBOT_NAME ROS_DOMAIN_ID USE_SIM_TIME ROS_LOCALHOST_ONLY GUI MAP TURTLEBOT3_MODEL CAMERA_TOPIC,\
  $(eval ENV_ORIGIN_$(name) := $(origin $(name))))

##@ Variables
## Full robot namespace such as tb_ada
export ROBOT_NAME ?=
## DDS domain assigned by the demonstrator
export ROS_DOMAIN_ID ?=
## Use the simulation clock
export USE_SIM_TIME ?= true
## Keep ROS traffic on this machine
export ROS_LOCALHOST_ONLY ?= 1
## Open the simulator GUI
export GUI ?= true
## Map YAML to load
export MAP ?= maps/arena.yaml
## TurtleBot3 model
export TURTLEBOT3_MODEL ?= burger
## Override the target using the assigned fruit label
export TARGET_FRUIT ?=
## Override the decoded image topic for the camera check
export CAMERA_TOPIC ?=

# make settings
SHELL := /bin/bash
.DEFAULT_GOAL := help

# configuration: .env, shell, defaults
DEFAULT_VARS := USE_SIM_TIME ROS_LOCALHOST_ONLY GUI MAP TURTLEBOT3_MODEL
CONFIG_VARS := ROBOT_NAME ROS_DOMAIN_ID $(DEFAULT_VARS) CAMERA_TOPIC

# mast-head
COLOUR_RESET  := \033[0m
COLOUR_YELLOW := \033[33m
COLOUR_CYAN   := \033[36m
DISPLAY_GOALS := $(if $(MAKECMDGOALS),$(MAKECMDGOALS),help)
source_of = $(strip $(or \
  $(if $(filter command line,$(origin $(1))),command line),\
  $(if $(filter file,$(ENV_ORIGIN_$(1))),$(or $(ENV_FILE),.env)),\
  $(if $(findstring environment,$(ENV_ORIGIN_$(1))),shell),\
  $(if $(filter $(1),$(DEFAULT_VARS)),Makefile default,unset)))

# commands
PYTHON ?= bash scripts/python.sh
ROS_BASE := source /opt/ros/humble/setup.bash && if [[ -f "$$HOME/turtlebot3_ws/install/local_setup.bash" ]]; then source "$$HOME/turtlebot3_ws/install/local_setup.bash"; fi &&
ROS_OVERLAY := $(ROS_BASE) source ros2_ws/install/setup.bash &&
.PHONY: mast-head help require-robot require-sim build sim localise mapping nav \
	rviz teleop pose mission check check-hardware

mast-head:
	@printf '$(COLOUR_CYAN)==>$(COLOUR_RESET) Lab 7: ArUco Markers and CV\n'
	@printf '$(COLOUR_CYAN)==>$(COLOUR_RESET) Command: $(COLOUR_YELLOW)%s$(COLOUR_RESET)\n' '$(DISPLAY_GOALS)'
	@printf '\n$(COLOUR_CYAN)ROS variables: $(COLOUR_RESET)\n'
	@args=( $(foreach name,$(CONFIG_VARS),"$(name):$(call source_of,$(name))") ); \
	for spec in "$${args[@]}"; do \
		name=$${spec%%:*}; source=$${spec#*:}; \
		printf '  %s: $(COLOUR_YELLOW)%s$(COLOUR_RESET) (source: %s)\n' "$$name" "$${!name:-<unset>}" "$$source"; \
	done
	@printf '\n'

##@ Main commands
help: mast-head ## Show available commands
	@printf '\nUsage: $(COLOUR_YELLOW)make <command> [VARIABLE=value]$(COLOUR_RESET)\n'
	@awk '\
		function row(name, text) { printf "  %-17s %s\n", name, text } \
		FNR == 1 { note = "" } \
		{ sub(/\r$$/, "") } \
		/^##@ / { printf "\n$(COLOUR_CYAN)%s$(COLOUR_RESET)\n", substr($$0, 5); note = ""; next } \
		/^## / { note = substr($$0, 4); next } \
		/^ *((override|export|private)[ \t]+)*[a-zA-Z0-9_.-]+[ \t]*(:|::|:::|[!?+])?=/ { \
			if (note != "") { \
				name = $$0; sub(/^ *((override|export|private)[ \t]+)*/, "", name); \
				sub(/[^a-zA-Z0-9_.-].*$$/, "", name); row(name, note) \
			} \
			note = ""; next \
		} \
		{ note = "" } \
		/^ *[a-zA-Z0-9_.-]+[ \t]*:[^#]* ## / { \
			match($$0, /[a-zA-Z0-9_.-]+/); name = substr($$0, RSTART, RLENGTH); \
			match($$0, / ## /); row(name, substr($$0, RSTART + RLENGTH)) \
		}' $(MAKEFILE_LIST)

build: mast-head ## Build the Humble planner, mission and RViz display
	@$(ROS_BASE) mkdir -p ros2_ws/src && cd ros2_ws && \
	  vcs import src --input ../video.repos && \
	  rosdep install --from-paths ../packages src/encoded_ros_video/{decoding,rviz} --ignore-src -y && \
	  { ros2 pkg prefix ffmpeg_image_transport >/dev/null 2>&1 || \
	    $(if $(filter 0,$(shell id -u)),,sudo) apt-get install -y ros-humble-ffmpeg-image-transport; } && \
	  colcon build --base-paths ../packages src/encoded_ros_video --symlink-install \
	    --packages-up-to planner mission encoded_stream_rviz

build-local: ## Build from the local course dependencies
	@$(ROS_BASE) cd ros2_ws && colcon build --parallel-workers 2 --base-paths ../packages src/encoded_ros_video --symlink-install --packages-up-to planner mission encoded_stream_rviz

##@ Simulation and navigation
CAMERA_TRANSPORT ?= h264
sim: ## Start Gazebo in simulation time
	@$(ROS_BASE) exec ros2 launch ./launch/sim.launch.py "robot_name:=$$ROBOT_NAME" "gui:=$$GUI" "camera_transport:=$(CAMERA_TRANSPORT)"

localise: ## Start the supplied map and AMCL
	@$(ROS_BASE) exec ros2 launch ./launch/amcl.launch.py "robot_name:=$$ROBOT_NAME" "map_file:=$$MAP" "use_sim_time:=$$USE_SIM_TIME" "seed_start:=$$USE_SIM_TIME"

mapping: ## Start RTAB-Map with AMCL stopped
	@$(ROS_BASE) exec ros2 launch ./launch/rtab.launch.py "robot_name:=$$ROBOT_NAME" "use_sim_time:=$$USE_SIM_TIME"

.PHONY: na
na: nav ## Alias for nav

nav: ## Start Nav2; REAL saves the current start first unless UPDATE_START=false
ifeq ($(USE_SIM_TIME),false)
ifneq ($(UPDATE_START),false)
	@echo 'REAL: saving current stationary map pose as start before Nav2'
	@$(MAKE) --no-print-directory record-pose POINT=start REPLACE=true
endif
endif
	@$(ROS_OVERLAY) exec ros2 launch ./launch/nav.launch.py "robot_name:=$$ROBOT_NAME" "use_sim_time:=$$USE_SIM_TIME"

.PHONY: rviz-map
rviz-map: mast-head require-robot ## Open localisation without starting another ArUco publisher
rviz: ## Open the map and navigation view
rviz rviz-map:
	@$(ROS_OVERLAY) exec ros2 launch ./launch/rviz.launch.py "robot_name:=$$ROBOT_NAME" "use_sim_time:=$$USE_SIM_TIME" "fixed_frame:=map" "map_only:=$(if $(filter rviz-map,$@),true,false)"

teleop: ## Drive the robot after stopping Nav2
	@$(ROS_BASE) exec ros2 run turtlebot3_teleop teleop_keyboard --ros-args -r "cmd_vel:=/$$ROBOT_NAME/cmd_vel"

pose: ## Show the robot's position and heading in the map frame
	@$(ROS_BASE) exec ros2 run tf2_ros tf2_echo map "$$ROBOT_NAME/base_footprint"

##@ Marker reading
.PHONY: first-room
first-room: ## Check only the start to B1 and read one sign (Lab 9)
mission: ## Run the autonomous marker mission with recorded poses
mission first-room: mast-head require-robot
	@$(ROS_OVERLAY) export LAB7_RUN=$@ && exec ros2 run mission autonomous_search.py --ros-args \
		-r "__ns:=/$$ROBOT_NAME" -p "robot_name:=$$ROBOT_NAME" -p "use_sim_time:=$$USE_SIM_TIME"

##@ Checks
check-hardware: ## Check the configured TurtleBot is visible
	@$(ROS_BASE) python3 scripts/check_hardware.py "$$ROBOT_NAME"

check: ## Run the Lab 7 preflight for SIM or REAL
	@$(PYTHON) scripts/aruco.py --robot-name "$$ROBOT_NAME" \
		--use-sim-time "$$USE_SIM_TIME" \
		$(if $(strip $(CAMERA_TOPIC)),--image-topic "$$CAMERA_TOPIC" --check,--check-observations)

require-robot:
	@[[ "$$ROBOT_NAME" =~ ^tb_[A-Za-z0-9_]+$$ ]] || { printf 'Set ROBOT_NAME=tb_<NAME> in .env.\n' >&2; exit 2; }
	@[[ "$$ROS_DOMAIN_ID" =~ ^[0-9]+$$ ]] && (( 10#$$ROS_DOMAIN_ID <= 232 )) || { printf 'Set ROS_DOMAIN_ID to the assigned domain (0-232) in .env.\n' >&2; exit 2; }

require-sim:
	@[[ "$$USE_SIM_TIME" == true && "$$ROS_LOCALHOST_ONLY" == 1 ]] || { printf 'For SIM, set USE_SIM_TIME=true and ROS_LOCALHOST_ONLY=1 in .env.\n' >&2; exit 2; }

sim localise mapping nav rviz teleop pose mission check-hardware check: mast-head require-robot
sim: require-sim

ifeq ($(USE_SIM_TIME),true)
mission first-room: require-sim
else ifeq ($(USE_SIM_TIME),false)
mapping nav mission first-room: check-hardware
endif

.PHONY: record-pose verify-mission check-offline before-localise before-nav before-mission
check-offline: ## Test detector, navigation and mission evidence without ROS nodes
	@bash scripts/python.sh tests/check_aruco.py
	@$(ROS_OVERLAY) /usr/bin/python3 tests/check_task2.py && /usr/bin/python3 -m unittest discover -s tests

record-pose: require-robot ## Save one stationary REAL point, e.g. POINT=view1
	@$(ROS_OVERLAY) /usr/bin/python3 scripts/survey.py --point "$(POINT)" $(if $(filter true,$(REPLACE)),--replace)

verify-mission: require-robot ## Validate the selected room poses and target without moving
	@$(ROS_OVERLAY) /usr/bin/python3 scripts/survey.py

before-localise before-nav before-mission: require-robot
	@$(ROS_OVERLAY) /usr/bin/python3 scripts/survey.py --before $(@:before-%=%)

ifeq ($(USE_SIM_TIME),false)
localise: before-localise
nav: before-nav
mission first-room: before-mission
endif
mission: verify-mission

.PHONY: build-local sim-test vision-sim
vision-sim: require-sim ## Decode raw Gazebo frames with our Python ArUco detector
	@$(PYTHON) scripts/aruco.py --robot-name "$$ROBOT_NAME" --use-sim-time true

sim-test: require-sim ## End-to-end SIM only, e.g. make sim-test TARGET_FRUIT=apple
	@/usr/bin/python3 scripts/sim_run.py --fruit "$(or $(TARGET_FRUIT),strawberry)"

.PHONY: status report
status: ## Check map and survey completeness without starting ROS nodes
	@$(ROS_OVERLAY) /usr/bin/python3 scripts/survey.py --status

report: ## Export tables and plot all attempts from the selected environment
	@/usr/bin/python3 scripts/report.py

.PHONY: check-map
check-map: ## Load my_arena using Nav2 on a local test domain, with no robot
	@$(ROS_BASE) /usr/bin/python3 scripts/check_map_server.py

.PHONY: inspect
inspect: ## Inspect existing physical publishers and map before launching duplicates
	@$(ROS_BASE) /usr/bin/python3 scripts/inspect_real.py

#!/usr/bin/env bash
set -e

CONTAINER=comp0182-assignment1

# Start the Docker service if needed
if ! systemctl is-active --quiet docker; then
    sudo systemctl start docker
fi

# Start the existing container if needed
running=$(sudo docker inspect -f '{{.State.Running}}' "$CONTAINER")

if [[ "$running" != "true" ]]; then
    sudo docker start "$CONTAINER"
fi

# Open a Bash terminal inside the container
exec sudo docker exec -it "$CONTAINER" bash
# Agent image (T3.2): Claude Code plus the tools the agent and the runner's checks use.
# No secrets are baked in. The runner passes CLAUDE_CODE_OAUTH_TOKEN at run time.
FROM node:22-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends git python3 luajit ca-certificates \
 && rm -rf /var/lib/apt/lists/*
RUN npm install -g @anthropic-ai/claude-code && npm cache clean --force
# Claude Code refuses to skip permissions as root, and the agent needs no root anyway.
RUN useradd -m -u 1500 agent
USER agent
WORKDIR /work

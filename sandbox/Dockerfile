# Agent image (T3.2): Claude Code plus the tools the agent and the runner's checks use.
# No secrets are baked in. The runner passes CLAUDE_CODE_OAUTH_TOKEN at run time.
FROM node:22-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends git python3 luajit ca-certificates \
 && rm -rf /var/lib/apt/lists/*
RUN npm install -g @anthropic-ai/claude-code && npm cache clean --force
# .NET SDK and the test packages for projects/Survivor (T4.0). Restored here because the
# sandbox has no network at run time. The cache is outside the home folder, which is a tmpfs.
COPY --from=mcr.microsoft.com/dotnet/sdk:10.0 /usr/share/dotnet /usr/share/dotnet
ENV DOTNET_ROOT=/usr/share/dotnet NUGET_PACKAGES=/opt/nuget DOTNET_CLI_HOME=/tmp \
    DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 \
    DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1
COPY nuget/Restore.csproj /tmp/restore/
RUN ln -s /usr/share/dotnet/dotnet /usr/local/bin/dotnet \
 && dotnet restore /tmp/restore/Restore.csproj && rm -rf /tmp/restore /tmp/.dotnet
# Claude Code refuses to skip permissions as root, and the agent needs no root anyway.
RUN useradd -m -u 1500 agent
USER agent
WORKDIR /work

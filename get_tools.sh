#!/usr/bin/env zsh
tool=$1

declare -A tool_urls

tool_urls=(
    ["pspy64"]="https://github.com/DominicBreuker/pspy/releases/download/latest/pspy64"
    ["pspy32"]="https://github.com/DominicBreuker/pspy/releases/download/latest/pspy32"
    ["pspy64s"]="https://github.com/DominicBreuker/pspy/releases/download/latest/pspy64s"
    ["pspy32s"]="https://github.com/DominicBreuker/pspy/releases/download/latest/pspy32s"
    ["ligolo-ng-agent"]="https://github.com/nicocha30/ligolo-ng/releases/download/v0.9.3/ligolo-ng_agent_0.9.3_linux_amd64.tar.gz"
    ["ligolo-ng-proxy"]="https://github.com/nicocha30/ligolo-ng/releases/download/v0.9.3/ligolo-ng_server_0.9.3_linux_amd64.tar.gz"
    ["ligolo-ng-agent-windows"]="https://github.com/nicocha30/ligolo-ng/releases/download/v0.9.3/ligolo-ng_agent_0.9.3_windows_amd64.zip"
    ["linpeas"]="https://github.com/peass-ng/PEASS-ng/releases/download/latest/linpeas.sh"
    ["winpeas"]="https://github.com/peass-ng/PEASS-ng/releases/download/latest/winPEASany.exe"
    ["chisel"]="https://github.com/jpillora/chisel/releases/download/v1.12.0/chisel_1.12.0_linux_amd64.gz"
    ["chisel-windows"]="https://github.com/jpillora/chisel/releases/download/v1.12.0/chisel_1.12.0_windows_amd64.gz"
)

if [[ -z "${tool_urls[$tool]}" ]]; then
    echo "Tool not found. Available tools are: ${!tool_urls[@]}"
    exit 1
fi

tool_url="${tool_urls[$tool]}"

echo "Downloading $tool from $tool_url..."

if [[ "$tool" == *"ligolo-ng-agent"* || "$tool" == *"ligolo-ng-proxy"* ]]; then
    if [[ "$tool" == *"ligolo-ng-agent"* ]]; then
        $tool="agent"
        wget -q --show-progress "$tool_url" -O "${tool}.tar.gz"
        tar -xzf "${tool}.tar.gz"
        rm "${tool}.tar.gz"
    else
        $tool="proxy"
        wget -q --show-progress "$tool_url" -O "${tool}.tar.gz"
        tar -xzf "${tool}.tar.gz"
        rm "${tool}.tar.gz"
    fi
elif [[ "$tool" == *"ligolo-ng-agent-windows"* ]]; then
    wget -q --show-progress "$tool_url" -O "${tool}.zip"
    unzip -q "${tool}.zip"
    rm "${tool}.zip"
elif [[ "$tool" == *"chisel"* ]]; then
    wget -q --show-progress "$tool_url" -O "${tool}.gz"
    gunzip "${tool}.gz"
else
    wget -q --show-progress "$tool_url" -O "$tool"
fi
chmod +x "$tool"

echo "Downloaded and made $tool executable."
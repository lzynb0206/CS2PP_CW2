#!/bin/zsh
cd -- "${0:A:h}" || exit 1
if [[ ! -x .venv/bin/python ]]; then
  print '请先按照 README.md 创建 Python 3.13.9 虚拟环境并安装依赖。'
  read '?按回车退出。'
  exit 1
fi
export MPLCONFIGDIR="$PWD/.mplconfig"
.venv/bin/python main.py
if [[ $? -ne 0 ]]; then
  read '?启动失败，请查看上方提示。按回车退出。'
fi

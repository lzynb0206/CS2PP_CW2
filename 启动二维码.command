#!/bin/zsh
cd -- "${0:A:h}" || exit 1
if [[ ! -x .venv/bin/python ]]; then
  print '未找到虚拟环境，请使用 Python 3.13.9 在项目目录执行：'
  print 'python3 -m venv .venv'
  print '.venv/bin/python -m pip install -r requirements.txt'
  read '?按回车退出。'
  exit 1
fi
export MPLCONFIGDIR="$PWD/.mplconfig"
.venv/bin/python main.py
if [[ $? -ne 0 ]]; then
  read '?启动失败，请查看上方提示。按回车退出。'
fi

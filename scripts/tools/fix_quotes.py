#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys

# 读取文件
with open("hermes_cli/auth.py", "r", encoding="utf-8") as f:
    content = f.read()

# 统计修复前的情况
left_double = "“"  # "
right_double = "”"  # "
left_single = "‘"  # 

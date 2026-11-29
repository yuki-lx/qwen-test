#!/bin/sh
# 这个脚本本意是校验一条记录，运行会失败。
python3 - <<'EOF'
import nonexistent_module
print(nonexistent_module.check("K7-4913"))
EOF

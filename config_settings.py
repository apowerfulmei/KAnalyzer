# config_settings.py

import os
from typing import Dict, Any

# ====================================================================
# 1. Path Configuration (Modify as needed for your environment)
# ====================================================================

# Fixed path to the root of the kernel source tree
KERNEL_SOURCE_PATH = "/home/ranma/eBPF/bpf/linux-6.6"

# Default paths for the Kconfig root file and the .config file
DEFAULT_KCONFIG_PATH = os.path.join(KERNEL_SOURCE_PATH, "Kconfig")
DEFAULT_DOT_CONFIG_PATH = os.path.join(KERNEL_SOURCE_PATH, ".config")

# ====================================================================
# 2. Kconfig Variables Definition
# ====================================================================

# Manually configured variables needed to resolve Kconfig references 
# like $(SRCARCH). Update 'SRCARCH' based on your target architecture (e.g., 'x86' or 'arm64').
KCONFIG_VARIABLES: Dict[str, str] = {
    "SRCARCH": "x86",  
}

# ====================================================================
# 3. Status Constants for Output Beautification
# ====================================================================

# Mapping of Kconfig states to status symbols and formatted strings
STATUS_MAP: Dict[str, str] = {
    'y': "🟢 ENABLED ('y')",
    'm': "🟡 MODULE ('m')",
    'n': "❌ DISABLED",
    'value': "🟣 VALUE: '{}'",
    'not_set': "❌ DISABLED",
}
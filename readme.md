
-----

# KAnalyzer (Kconfig Analyzer)

## 📖 Overview

The KAnalyzer is a custom-built, modular Python tool designed to recursively trace and visualize the dependency chain (`depends on`) and automatic selection impact (`selects`) of a specific Linux kernel configuration option.

Unlike simple Kconfig file parsers, this tool handles the complex multi-file structure of the Linux kernel source tree by recursively loading Kconfig files referenced via `source` statements and managing Kconfig variable resolution (e.g., `$(SRCARCH)`).

## ✨ Key Features

  * **Recursive Kconfig Tree Loading:** Automatically traverses and parses the entire kernel Kconfig hierarchy by handling `source` includes.
  * **Dependency Tree Visualization:** Presents the `depends on` chain in a clear, hierarchical, tree-like structure using Unicode symbols.
  * **Status Indicators:** Shows the current status of each option in the dependency chain (e.g., `🟢 ENABLED`, `❌ DISABLED`) based on your kernel's `.config` file.
  * **Modular Architecture:** Designed with high cohesion and low coupling across three distinct modules (`config_settings`, `kconfig_parser`, `analyzer`).
  * **Kconfig Variable Support:** Supports manual configuration of environment variables like `$(SRCARCH)` to ensure correct file path resolution.
  * **Selects Impact Report:** Lists all options that are automatically enabled (`selects`) when the target option is chosen.

## 🛠️ Project Structure

The tool is organized into the following modules:

| Module | Responsibility | Description |
| :--- | :--- | :--- |
| `config_settings.py` | **Configuration** | Stores all global constants, file paths (`KERNEL_SOURCE_PATH`), Kconfig variables (`SRCARCH`), and status mapping for output. |
| `kconfig_parser.py` | **Core Logic** | Handles file I/O, regular expression parsing of Kconfig syntax, recursive file loading, and `.config` file loading. |
| `analyzer.py` | **Presentation/Main** | Contains the user interface (`main` function), recursive dependency tree drawing logic, and result beautification. |

## 🚀 Getting Started

### 1\. Setup

1.  **Organize Files:** Create a directory (e.g., `kconfig_project`) and place the three Python files (`config_settings.py`, `kconfig_parser.py`, `analyzer.py`) inside it, along with an empty `__init__.py`.
2.  **Verify Paths:** Ensure the `KERNEL_SOURCE_PATH` in `config_settings.py` is correctly pointing to your kernel source directory (`/home/ranma/eBPF/bpf/linux-6.6`).

### 2\. Configuration

**Crucially, configure the architecture variable:**

Open `config_settings.py` and modify the `KCONFIG_VARIABLES` dictionary to match your target architecture (e.g., `x86`, `arm64`):

```python
# config_settings.py

KCONFIG_VARIABLES: Dict[str, str] = {
    "SRCARCH": "x86",  # <-- CHANGE THIS IF YOUR ARCHITECTURE IS DIFFERENT
}
```

### 3\. Execution

Run the analysis tool from the command line using the `analyzer.py` script, specifying the configuration option you wish to analyze (without the `CONFIG_` prefix).

```bash
# Analyze the BPF configuration option
python analyzer.py BPF 

# Analyze a different option, for example, KVM
python analyzer.py KVM

# You can also specify custom paths if they differ from the defaults:
python analyzer.py DM_VERITY -k /path/to/my/custom/Kconfig -c /path/to/my/custom/.config
```

## 💡 Example Output

The output is designed for clarity, using visual indicators and a hierarchical tree structure:

```
================================================================================
🔎 KCONFIG RECURSIVE DEPENDENCY ANALYSIS: CONFIG_DEBUG_INFO_BTF
================================================================================

### 🎯 Dependency Chain (depends on) Trace
--------------------------------------------------------------------------------
├─ **CONFIG_DEBUG_INFO_BTF** (🟢 ENABLED ('y'))
│   ↳ Expression: `!DEBUG_INFO_DWARF5 || PAHOLE_VERSION >= 121`
│   ├─ **CONFIG_DEBUG_INFO_DWARF5** (❌ DISABLED)
│   │   ↳ Expression: `!CC_IS_CLANG || AS_IS_LLVM || (AS_IS_GNU && AS_VERSION >= 23502 && AS_HAS_NON_CONST_LEB128)`
│   │   ├─ **CONFIG_AS_HAS_NON_CONST_LEB128** (🟢 ENABLED ('y'))
│   │   │   ↳ Expression: `DEBUG_KERNEL`
│   │       ├─ **CONFIG_DEBUG_KERNEL** (🟢 ENABLED ('y'))
│   │   ├─ **CONFIG_AS_IS_GNU** (🟢 ENABLED ('y'))
│   │   ├─ **CONFIG_AS_IS_LLVM** (❌ DISABLED)
│   │   ├─ **CONFIG_AS_VERSION** (🟣 VALUE: '23800')
│       ├─ **CONFIG_CC_IS_CLANG** (❌ DISABLED)
    ├─ **CONFIG_PAHOLE_VERSION** (🟣 VALUE: '125')

⚠️ **Important Note:** This tool does not evaluate boolean expressions. Please manually check if any `❌ DISABLED` symbols in the chain affect the final outcome.

### 🔗 'Selects' Impact
--------------------------------------------------------------------------------
This option does not automatically select or enable any other options.

================================================================================
```
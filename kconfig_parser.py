# kconfig_parser.py

import re
import os
from typing import List, Dict, Set
# Import necessary components from the configuration module
from config_settings import KERNEL_SOURCE_PATH, KCONFIG_VARIABLES

# Type aliases for clarity
ConfigData = Dict[str, Dict[str, str | List[str]]]
CurrentConfig = Dict[str, str]

# --- Helper Functions ---

def _replace_kconfig_variables(path: str) -> str:
    """
    Replaces Kconfig variable references (like $(VAR) or ${VAR}) in a path string 
    with their defined values from KCONFIG_VARIABLES.
    """
    for var, value in KCONFIG_VARIABLES.items():
        # Replace both $(VAR) and ${VAR} formats
        path = path.replace(f"$({var})", value).replace(f"${{{var}}}", value)
    return path

def _parse_kconfig_file(
    file_path: str, 
    configs: ConfigData,
    visited_files: Set[str]
) -> None:
    """
    Recursively parses a single Kconfig file, tracing 'source' statements.
    
    The core logic identifies 'config', 'depends on', 'select', and 'source' 
    statements using regular expressions and populates the 'configs' dictionary.
    """
    abs_file_path = os.path.abspath(file_path)

    if abs_file_path in visited_files:
        return
        
    visited_files.add(abs_file_path)

    try:
        with open(abs_file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except FileNotFoundError:
        # File not found warning (common for architecture-specific Kconfig files)
        print(f"❌ Warning: Source file not found: {abs_file_path}")
        return
    except Exception as e:
        print(f"❌ Warning: Error reading file {abs_file_path}: {e}")
        return

    current_config: Optional[str] = None
    
    # Regular expressions for Kconfig syntax parsing
    config_pattern = re.compile(r'^\s*config\s+([A-Z0-9_]+)')
    depends_pattern = re.compile(r'^\s*depends\s+on\s+(.*)')
    select_pattern = re.compile(r'^\s*select\s+([A-Z0-9_]+)')
    # Handles paths with or without quotes
    source_pattern = re.compile(r'^\s*source\s+["\']?([^"\']+)["\']?')
    
    for line in lines:
        line = line.strip()
        
        # 1. Identify 'source' statements and recurse
        source_match = source_pattern.match(line)
        if source_match:
            source_path = source_match.group(1).strip()
            
            # Simple check to filter out likely help/comment text that was misidentified as a path
            if ' ' in source_path or source_path.endswith('.'):
                 continue

            # Resolve Kconfig variables (e.g., $(SRCARCH))
            source_path = _replace_kconfig_variables(source_path)
            
            # Construct the new path relative to the KERNEL_SOURCE_PATH
            new_path = os.path.join(KERNEL_SOURCE_PATH, source_path)
            new_path = os.path.normpath(new_path)
            
            # Recursive call
            _parse_kconfig_file(new_path, configs, visited_files)
            continue
            
        # 2. Identify new 'config' blocks
        config_match = config_pattern.match(line)
        if config_match:
            current_config = config_match.group(1)
            if current_config not in configs:
                # Initialize data structure for the new configuration symbol
                configs[current_config] = {'depends_on_raw': '', 'selects': []}
            continue
        
        # 3. Extract 'depends on' and 'select' within a config block
        if current_config and current_config in configs:
            depends_match = depends_pattern.match(line)
            if depends_match:
                # Store the raw dependency expression
                configs[current_config]['depends_on_raw'] = depends_match.group(1).strip()
                continue
                
            select_match = select_pattern.match(line)
            if select_match:
                # Accumulate 'selects'
                configs[current_config]['selects'].append(select_match.group(1).strip())
                continue

# --- Public Interfaces ---

def load_kconfig_tree(root_kconfig_path: str) -> ConfigData:
    """
    Starts the recursive loading process from the root Kconfig file.
    """
    print(f"✅ Starting recursive Kconfig tree parsing (Root: {root_kconfig_path}) ...")
    
    if not os.path.exists(root_kconfig_path):
        print(f"❌ Error: Kconfig root file not found: {root_kconfig_path}")
        return {}
        
    configs: ConfigData = {}
    visited_files: Set[str] = set()
    
    _parse_kconfig_file(root_kconfig_path, configs, visited_files)
    
    print(f"✅ Kconfig tree parsing complete. Found {len(configs)} configuration symbols across {len(visited_files)} files.")
    return configs

def load_current_config(dot_config_path: str) -> CurrentConfig:
    """
    Reads the .config file and returns a dictionary of CONFIG_SYMBOLs and their values.
    """
    print(f"✅ Reading current .config file: {dot_config_path}")
    current_config: CurrentConfig = {}
    config_pattern = re.compile(r'^CONFIG_([A-Z0-9_]+)=(.*)')
    
    try:
        with open(dot_config_path, 'r', encoding='utf-8') as f:
            for line in f:
                match = config_pattern.match(line)
                if match:
                    symbol = match.group(1)
                    # Remove surrounding quotes from string values
                    value = match.group(2).strip().strip('"')
                    current_config[symbol] = value
    except FileNotFoundError:
        print(f"❌ Error: .config file not found: {dot_config_path}")
        return {}
        
    return current_config

def extract_symbols_from_expression(expression: str) -> List[str]:
    """
    Extracts all potential configuration symbols from a dependency expression.
    """
    if not expression:
        return []
    
    # Matches symbols that start with (CONFIG_) and an uppercase letter
    symbol_regex = r'\b(CONFIG_)?([A-Z][A-Z0-9_]+)\b'
    found_symbols = []
    
    for match in re.finditer(symbol_regex, expression):
        symbol_name = match.group(2)
        
        # Filter out common Kconfig keywords, values, and operators
        if symbol_name.lower() in ('y', 'n', 'm', 'defconfig', 'default', 'bool', 'int', 'string', 'hex', 'tristate', 'if', 'else', 'endif', 'source', 'menu', 'endmenu', 'depends', 'on', 'select', 'main', 'option', 'arch'):
            continue
            
        found_symbols.append(symbol_name)
        
    return sorted(list(set(found_symbols)))
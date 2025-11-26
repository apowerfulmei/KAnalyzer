# analyzer.py

import argparse
import sys
from typing import Set, Dict
# Import modules
import kconfig_parser
from config_settings import DEFAULT_KCONFIG_PATH, DEFAULT_DOT_CONFIG_PATH, STATUS_MAP

# --- Helper Functions ---

def get_config_state(symbol: str, current_config: kconfig_parser.CurrentConfig) -> str:
    """
    Retrieves the state of a configuration symbol from the current .config file,
    using defined status symbols for output.
    """
    if symbol not in current_config:
        return STATUS_MAP['not_set']
    
    value = current_config[symbol]
    if value == 'y':
        return STATUS_MAP['y']
    elif value == 'm':
        return STATUS_MAP['m']
    elif value:
        return STATUS_MAP['value'].format(value)
    else:
        return STATUS_MAP['not_set']

def draw_dependency_tree(
    symbol: str, 
    kconfigs: kconfig_parser.ConfigData, 
    current_config: kconfig_parser.CurrentConfig, 
    visited: Set[str], 
    prefix: str = ""
):
    """
    Recursively draws the dependency tree using Unicode characters (├─, └─, │).
    """
    # 1. Check visited status (prevent infinite recursion due to dependency loops)
    if symbol in visited:
        print(f"{prefix}🔁 CONFIG_{symbol}: 🔁 Already visited (potential loop)")
        return
    
    visited.add(symbol)
    
    # 2. Get info and state
    is_defined = symbol in kconfigs
    config_info = kconfigs.get(symbol, {})
    raw_dependency = config_info.get('depends_on_raw', '')
    state = get_config_state(symbol, current_config)

    # 3. Print the current node
    if is_defined:
        print(f"{prefix}├─ **CONFIG_{symbol}** ({state})")
    else:
        print(f"{prefix}├─ **CONFIG_{symbol}** ({state}) ⚠️ Definition not found")


    # 4. Recursively check dependencies
    if raw_dependency and is_defined:
        involved_symbols = kconfig_parser.extract_symbols_from_expression(raw_dependency)
        
        print(f"{prefix}│   ↳ Expression: `{raw_dependency}`")
        
        if involved_symbols:
            for i, dep_sym in enumerate(involved_symbols):
                # Calculate the prefix for the next level: use ' ' for the last item, '|' otherwise
                is_last = (i == len(involved_symbols) - 1)
                prefix_next = prefix + ("    " if is_last else "│   ")
                
                draw_dependency_tree(dep_sym, kconfigs, current_config, visited, prefix_next)
    
    # Note: 'visited' is not cleared to prevent cross-branch loops from causing infinite recursion
    

# --- Main Analysis Function ---

def analyze_config(target_symbol: str, kconfigs: kconfig_parser.ConfigData, current_config: kconfig_parser.CurrentConfig):
    """
    Initiates the recursive analysis and prints the beautifully formatted results.
    """
    target_symbol = target_symbol.upper()
    
    print("\n" + "="*80)
    print(f"🔎 KCONFIG RECURSIVE DEPENDENCY ANALYSIS: CONFIG_{target_symbol}")
    print("="*80)
    
    if target_symbol not in kconfigs:
        print(f"🚨 Error: Target option **{target_symbol}** not found in the parsed Kconfig tree.")
        return

    # 1. Dependency Chain Analysis
    print("\n### 🎯 Dependency Chain (depends on) Trace")
    print("--------------------------------------------------------------------------------")
    
    # Start recursive check from the target symbol
    draw_dependency_tree(target_symbol, kconfigs, current_config, set(), prefix="")
    
    print("\n⚠️ **Important Note:** This tool does not evaluate boolean expressions. Please manually check if any `❌ DISABLED` symbols in the chain affect the final outcome.")
        
    # 2. 'Selects' Impact Analysis
    config_info = kconfigs[target_symbol]
    selects = config_info.get('selects', [])
    
    print("\n### 🔗 'Selects' Impact")
    print("--------------------------------------------------------------------------------")

    if selects:
        print("Enabling CONFIG_{} will automatically select or enable the following options:\n".format(target_symbol))
        
        # Use a formatted table for clean output
        print("| Option Name | Current State | Description |")
        print("| :--- | :--- | :--- |")
        
        for sel in selects:
            symbol = sel.replace('CONFIG_', '')
            state = get_config_state(symbol, current_config)
            print(f"| CONFIG_{symbol} | {state} | Enabling {target_symbol} will enforce this state |")
    else:
        print("This option does not automatically select or enable any other options.")
    
    print("\n" + "="*80)


def main():
    """
    Main function to handle command-line arguments and orchestrate the analysis.
    """
    parser = argparse.ArgumentParser(
        description="Modular Kconfig Dependency Analysis Tool.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        'target_config',
        help="The symbol name of the target configuration option (e.g., BPF, no CONFIG_ prefix needed)."
    )
    parser.add_argument(
        '-k', '--kconfig-path',
        default=DEFAULT_KCONFIG_PATH,
        help=f"Path to the root Kconfig file (Default: {DEFAULT_KCONFIG_PATH})."
    )
    parser.add_argument(
        '-c', '--dot-config-path',
        default=DEFAULT_DOT_CONFIG_PATH,
        help=f"Path to the current kernel .config file (Default: {DEFAULT_DOT_CONFIG_PATH})."
    )

    args = parser.parse_args()

    try:
        # 1. Load Kconfig Tree
        kconfigs = kconfig_parser.load_kconfig_tree(args.kconfig_path)
        if not kconfigs:
            return
        
        # 2. Load Current .config
        current_config = kconfig_parser.load_current_config(args.dot_config_path)
        if not current_config:
            print("⚠️ Warning: .config file failed to load or is empty. All statuses will show as 'DISABLED'.")

        # 3. Analyze and Print
        analyze_config(args.target_config.upper(), kconfigs, current_config)
    except Exception as e:
        print("\nFATAL ERROR: A critical Python exception occurred during execution.")
        import traceback
        traceback.print_exc(file=sys.stderr)

if __name__ == "__main__":
    main()
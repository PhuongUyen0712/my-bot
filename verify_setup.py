"""
Setup Verification Script
Checks all dependencies and configuration before running main evaluation.
"""

import sys
import os

def check_python_version():
    """Check Python version >= 3.8."""
    version = sys.version_info
    print(f"✓ Python {version.major}.{version.minor}.{version.micro}", end='')
    if version.major >= 3 and version.minor >= 8:
        print(" (OK)\n")
        return True
    else:
        print(" (REQUIRES 3.8+)\n")
        return False

def check_import(package_name, display_name=None, skip_actual_import=False, pip_name=None):
    """Try importing a package (with timeout to avoid hanging)."""
    display_name = display_name or package_name
    try:
        if skip_actual_import:
            # For heavy packages like ragas, just check pip list
            import subprocess
            result = subprocess.run(
                [sys.executable, '-m', 'pip', 'show', pip_name or package_name],
                capture_output=True,
                timeout=5
            )
            if result.returncode == 0:
                print(f"✓ {display_name} (installed)")
                return True
            else:
                print(f"✗ {display_name} - NOT INSTALLED")
                print(f"  Install with: pip install {package_name}")
                return False
        else:
            __import__(package_name)
            print(f"✓ {display_name}")
            return True
    except (ImportError, TimeoutError, Exception) as e:
        print(f"✗ {display_name} - ERROR (may need install)")
        print(f"  Install with: pip install {package_name}")
        return False

def check_file(filepath):
    """Check if file exists."""
    if os.path.exists(filepath):
        size_mb = os.path.getsize(filepath) / (1024*1024)
        print(f"✓ {filepath} ({size_mb:.1f} MB)")
        return True
    else:
        print(f"✗ {filepath} - NOT FOUND")
        return False

def check_openai_key():
    """Check if OpenAI API key is set."""
    if os.getenv('OPENAI_API_KEY'):
        key = os.getenv('OPENAI_API_KEY')
        masked = key[:10] + '...' + key[-4:] if len(key) > 14 else '***'
        print(f"✓ OPENAI_API_KEY set ({masked})")
        return True
    else:
        print(f"✗ OPENAI_API_KEY - NOT SET")
        print("  Set with: $env:OPENAI_API_KEY = 'sk-...'")
        return False

def main():
    print("="*60)
    print("SETUP VERIFICATION")
    print("="*60 + "\n")
    
    checks = []
    
    # Python version
    print("Python Environment:")
    checks.append(check_python_version())
    
    # Required imports
    print("Required Packages:")
    checks.append(check_import('pandas', 'pandas'))
    checks.append(check_import('numpy', 'numpy'))
    checks.append(check_import('datasets', 'datasets'))
    checks.append(check_import('ragas', 'ragas', skip_actual_import=True, pip_name='ragas'))
    checks.append(check_import('langchain_openai', 'langchain-openai', skip_actual_import=True, pip_name='langchain-openai'))
    checks.append(check_import('langchain', 'langchain-core', skip_actual_import=True, pip_name='langchain-core'))
    print()
    
    # Input data
    print("Input Data:")
    checks.append(check_file('results/experiments/all_experiments_results.csv'))
    print()
    
    # API configuration
    print("API Configuration:")
    checks.append(check_openai_key())
    print()
    
    # Summary
    print("="*60)
    passed = sum(checks)
    total = len(checks)
    print(f"Status: {passed}/{total} checks passed")
    print("="*60)
    
    if passed == total:
        print("\n✓ All checks passed! Ready to run evaluation:")
        print("  python ragas_thesis_evaluation.py")
        return 0
    else:
        print(f"\n✗ {total - passed} check(s) failed. See above for fixes.")
        print("\nQuick install command:")
        print("  pip install pandas numpy datasets ragas langchain-openai langchain-core")
        return 1

if __name__ == '__main__':
    sys.exit(main())

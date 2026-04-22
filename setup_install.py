"""
One-command installation script for RAGAS evaluation dependencies.
Run this BEFORE running ragas_thesis_evaluation.py
"""

import subprocess
import sys
import os

def run_command(cmd, description):
    """Run a shell command and report status."""
    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"{'='*60}")
    print(f"Command: {cmd}\n")
    
    result = subprocess.run(cmd, shell=True)
    if result.returncode != 0:
        print(f"\n✗ {description} FAILED")
        return False
    else:
        print(f"\n✓ {description} SUCCESS")
        return True

def main():
    print("\n" + "="*60)
    print("RAGAS EVALUATION - SETUP INSTALLATION")
    print("="*60)
    
    steps = [
        (
            "pip install ragas",
            "Installing RAGAS evaluation framework"
        ),
        (
            "pip install langchain-openai",
            "Installing OpenAI LangChain integration"
        ),
        (
            f"{sys.executable} verify_setup.py",
            "Verifying installation"
        ),
    ]
    
    results = []
    for cmd, desc in steps:
        results.append(run_command(cmd, desc))
    
    # Final summary
    print("\n" + "="*60)
    if all(results):
        print("✓ ALL INSTALLATIONS SUCCESS")
        print("="*60)
        print("\nNext steps:")
        print("1. Set OpenAI API key:")
        print("   $env:OPENAI_API_KEY = 'sk-your-key-here'")
        print("\n2. Run evaluation:")
        print("   python ragas_thesis_evaluation.py")
        return 0
    else:
        print("✗ SOME INSTALLATIONS FAILED")
        print("="*60)
        print("\nTroubleshooting:")
        print("- Ensure pip is up to date: pip install --upgrade pip")
        print("- Try: pip install --upgrade ragas langchain-openai")
        print("- Check internet connection")
        print("- Check Python version: python --version (requires 3.8+)")
        return 1

if __name__ == '__main__':
    sys.exit(main())

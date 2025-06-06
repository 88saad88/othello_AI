#!/usr/bin/env python3
"""
Setup script for Othello Game C Extension
==========================================

Compiles the C AI extension for optimal performance.
Falls back to Python implementation if compilation fails.

Usage:
    python setup.py build_ext --inplace
"""

from setuptools import setup, Extension
import sys
import os

# Configuration multi-plateforme
extra_compile_args = []
extra_link_args = []

if sys.platform == "win32":
    # Windows avec MSVC
    extra_compile_args = ['/O2', '/W3']
    extra_link_args = []
else:
    # Linux/MacOS avec GCC
    extra_compile_args = ['-O3', '-Wall']
    extra_link_args = []

# Get Python include directory
python_include = sys.prefix + '/include/python' + sys.version[:3]

# Extension C pour l'IA optimisée
othello_ai_module = Extension(
    'othello_ai',  # ← Version complexe optimisée
    sources=['src/othello_ai.c'],  # ← CORRIGÉ: version complexe avec toutes tes améliorations !
    include_dirs=['src'],
    extra_compile_args=extra_compile_args,
    extra_link_args=extra_link_args
)

# Configuration du package
setup(
    name='othello-game',
    version='1.0.0',
    description='Advanced Othello Game with C-optimized AI',
    long_description='''
    Jeu d'Othello moderne avec:
    - Interface web responsive  
    - IA avancée en C (performance optimale)
    - Multijoueur en ligne
    - Support multi-plateforme
    ''',
    author='Othello Project Team',
    python_requires='>=3.7',
    packages=['src'],
    ext_modules=[othello_ai_module],
    install_requires=[
        'flask>=2.0',
        'flask-socketio>=5.0',
        'python-socketio>=5.0',
    ],
    classifiers=[
        'Development Status :: 5 - Production/Stable',
        'Intended Audience :: End Users/Desktop',
        'Topic :: Games/Entertainment :: Board Games',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: C',
    ],
    entry_points={
        'console_scripts': [
            'othello-game=app:main',
        ],
    },
    zip_safe=False,
)

# Message d'aide post-installation
if __name__ == '__main__':
    print("\n🎮 Othello Game Setup")
    print("=" * 40)
    print("📦 Pour installer les dépendances:")
    print("   pip install -r requirements.txt")
    print("🚀 Pour compiler l'IA C (optionnel):")
    print("   python setup.py build_ext --inplace")
    print("🎯 Pour lancer le jeu:")
    print("   python app.py")
    print("🌐 Interface web: http://localhost:4322")
    print("=" * 40) 
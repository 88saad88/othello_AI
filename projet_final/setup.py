from setuptools import setup, Extension

module = Extension('othello_ai',
                  sources=['src/othello_ai.c'],
                  include_dirs=['src'])

setup(name='othello_ai',
      version='1.0',
      description='Othello AI implementation in C',
      ext_modules=[module]) 
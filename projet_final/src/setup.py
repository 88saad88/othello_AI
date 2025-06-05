from setuptools import setup, Extension

module = Extension('othello_ai',
                  sources=['othello_ai.c'])

setup(name='othello_ai',
      version='1.0',
      description='Othello AI implementation in C',
      ext_modules=[module]) 
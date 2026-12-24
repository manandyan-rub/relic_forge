"""Shared paths of the art scripts."""
import os, tempfile
APP=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'))+'/'
WORK=os.environ.get('ART_OUT',os.path.join(tempfile.gettempdir(),'last-petal-art')); os.makedirs(WORK,exist_ok=True)

import os,sys,ctypes
from pathlib import Path
import onnxruntime as ort
if sys.platform=='win32':
    folders=list((Path(sys.prefix)/'Lib/site-packages/nvidia').glob('*/bin'))
    handles=[os.add_dll_directory(str(d)) for d in folders]
    os.environ['PATH']=os.pathsep.join([str(d) for d in folders]+[os.environ['PATH']])
    ort.preload_dlls(directory="")
driver=ctypes.WinDLL('nvcuda.dll') if sys.platform=='win32' else ctypes.CDLL('libcuda.so.1')
name=ctypes.create_string_buffer(256)
if driver.cuInit(0) or driver.cuDeviceGetName(name,256,0):
    raise RuntimeError('NVIDIA device 0 unavailable. Check driver and GPU access.')
print('CUDA device 0:',name.value.decode(),flush=True)
providers=[('CUDAExecutionProvider',{'device_id':0,'use_tf32':0,'cudnn_conv_algo_search':'HEURISTIC'}),'CPUExecutionProvider']
def checked(model):
    session=getattr(model,'model',model)
    if session.get_providers()[0]!='CUDAExecutionProvider':
        raise RuntimeError('CUDA initialization failed. Check driver and GPU libraries.')
    session.disable_fallback()
    return model

"""Run JetPack's Python 3.10 ONNX Runtime over a private socket pair."""
import socket
import subprocess
import sys
import weakref
from multiprocessing.connection import Connection
from threading import Lock
from types import SimpleNamespace


def close(pipe, process):
    pipe.close()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


class Session:
    def __init__(self, graph, spec):
        parent, child = socket.socketpair()
        with child:
            process = subprocess.Popen(
                ["/opt/jetson/bin/python", __file__, str(child.fileno())],
                pass_fds=(child.fileno(),),
            )
        self.pipe = Connection(parent.detach())
        weakref.finalize(self, close, self.pipe, process)
        self.lock = Lock()
        self.pipe.send((str(graph), spec.provider_options[0], list(spec.overrides), spec.disabled_optimizers))
        self.inputs, self.outputs, self.meta = self.pipe.recv()

    def get_inputs(self):
        return self.inputs

    def get_outputs(self):
        return self.outputs

    def get_modelmeta(self):
        return self.meta

    def run(self, names, feed, options):
        with self.lock:
            self.pipe.send((names, feed))
            result = self.pipe.recv()
            if isinstance(result, str):
                raise RuntimeError(result)
            return result


def nodes(items):
    return [SimpleNamespace(name=x.name, shape=x.shape, type=x.type) for x in items]


if __name__ == "__main__":
    import onnxruntime as ort

    pipe = Connection(int(sys.argv[1]))
    graph, cuda, overrides, disabled = pipe.recv()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    for key, value in overrides:
        opts.add_free_dimension_override_by_name(key, value)
    session = ort.InferenceSession(graph, opts, providers=[("CUDAExecutionProvider", cuda), "CPUExecutionProvider"],
                                   disabled_optimizers=disabled)
    if session.get_providers()[0] != "CUDAExecutionProvider":
        raise RuntimeError("Jetson CUDA provider unavailable")
    print("CUDAExecutionProvider active for", graph, flush=True)
    pipe.send((nodes(session.get_inputs()), nodes(session.get_outputs()),
               SimpleNamespace(custom_metadata_map=session.get_modelmeta().custom_metadata_map)))
    while True:
        try:
            names, feed = pipe.recv()
        except EOFError:
            break
        try:
            pipe.send(session.run(names, feed))
        except Exception as error:
            pipe.send(str(error))

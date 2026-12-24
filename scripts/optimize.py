"""Build helper only. Run with onnx 1.19.1 and upstream decoder_model.onnx."""
from pathlib import Path
import sys
import onnx
from onnx import helper, TensorProto
src=Path(sys.argv[1])
m=onnx.load(src)
g=m.graph
enc=next(i for i in g.input if i.name=='encoder_hidden_states')
g.input.remove(enc)
static=[n for n in g.node if enc.name in n.input]
assert len(static)==12 and all(n.op_type=='MatMul' for n in static)
for a in static.copy():
    consumers=[n for n in g.node if a.output[0] in n.input]
    if len(consumers)==1 and consumers[0].op_type=='Add':
        static.append(consumers[0])
for node in static:
    g.node.remove(node)
outputs=[helper.make_tensor_value_info(name,TensorProto.FLOAT,['batch_size',578,256])
         for n in static for name in n.output if any(name in k.input for k in g.node)]
assert len(outputs)==12
g.input.extend(outputs)
weights=[i for i in g.initializer if any(i.name in n.input for n in static)]
for i in weights:
    g.initializer.remove(i)
p=helper.make_model(helper.make_graph(static,'kv',[enc],outputs,weights),
                    opset_imports=m.opset_import,ir_version=m.ir_version)
for name,model in [('kv',p),('decoder',m)]:
    onnx.checker.check_model(model)
    onnx.save(model,src.parent/(name+'.onnx'))

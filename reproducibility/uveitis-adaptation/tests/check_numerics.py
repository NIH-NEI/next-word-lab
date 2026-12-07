#!/usr/bin/env python3
"""Independent CPU fixtures for byte normalization, masks, LoRA and serialization.
Example: python tests/check_numerics.py --output /tmp/numerical-fixtures.json
--output: result JSON file; fixtures never load/update real downloaded models.
Uniform byte probabilities imply exactly eight bits per UTF-8 byte, including a
multibyte character. A tiny real causal transformer verifies zero-update identity,
frozen base weights, adapter-only gradients, changed logits, merge equivalence
and save/reload. These are implementation checks, not quality measurements.
"""
import argparse,copy,tempfile,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path);args=p.parse_args()
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import torch
from transformers import LlamaConfig,LlamaForCausalLM
from peft import PeftModel
from experiment_common import *
cfg=load(Path(__file__).resolve().parents[1]/'study_config.json');checks={};torch.set_num_threads(2)
class ByteTok:
 eos_token_id=0
 def encode(self,text,add_special_tokens=False):return list(text.encode('utf8'))
class Uniform(torch.nn.Module):
 def forward(self,input_ids,**kw):return type('Output',(),{'logits':torch.zeros((*input_ids.shape,256))})()
m=eval_texts(Uniform(),ByteTok(),[{'text':'Aé'}],2,'cpu');checks['all_utf8_bytes_scored']=m['tokens']==3 and m['utf8_bytes']==3;checks['uniform_bytes_exact_8_bpb']=abs(m['bits_per_byte']-8)<1e-6
x,y,mask=pack([[0,1,2],[0,3]],0,'cpu');checks['padding_not_a_target']=y.tolist()==[[1,2],[3,-100]] and mask.tolist()==[[1,1],[1,0]]
seed(42);original=LlamaForCausalLM(LlamaConfig(vocab_size=101,hidden_size=32,intermediate_size=64,num_hidden_layers=2,num_attention_heads=4,num_key_value_heads=2,attention_dropout=0.0));original.eval();ids=torch.tensor([[1,2,3,4]]);before=original(ids).logits.detach();model=add_adapter(copy.deepcopy(original),cfg);model.eval();checks['initial_adapter_identity']=torch.equal(before,model(ids).logits.detach());frozen={n:p.detach().clone() for n,p in model.named_parameters() if not p.requires_grad};opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=.01);model.train();loss=model(ids,labels=ids).loss;loss.backward();checks['only_adapter_gradients']=all(p.grad is None for n,p in model.named_parameters() if not p.requires_grad) and any(p.grad is not None and p.grad.abs().sum()>0 for n,p in model.named_parameters() if p.requires_grad);opt.step();model.eval();after=model(ids).logits.detach();checks['adaptation_changes_logits']=not torch.equal(before,after);checks['frozen_parameters_unchanged']=all(torch.equal(frozen[n],p) for n,p in model.named_parameters() if n in frozen)
with tempfile.TemporaryDirectory() as tmp:
 model.save_pretrained(tmp);reloaded=PeftModel.from_pretrained(copy.deepcopy(original),tmp).eval();checks['adapter_reload_equivalent']=torch.allclose(after,reloaded(ids).logits.detach(),atol=1e-7,rtol=1e-6);merged=reloaded.merge_and_unload().eval();checks['adapter_merge_equivalent']=torch.allclose(after,merged(ids).logits.detach(),atol=1e-7,rtol=1e-6)
# Unequal-length microbatches must equal one token-weighted padded batch.
a=copy.deepcopy(model).train();b=copy.deepcopy(model).train();groups=[[0,1,2,3],[0,4,5]];targets=sum(len(t)-1 for t in groups)
x,y,mask=pack(groups,0,'cpu');torch.nn.functional.cross_entropy(a(input_ids=x,attention_mask=mask).logits.flatten(0,1),y.flatten(),ignore_index=-100,reduction='sum').div(targets).backward()
for block in groups:
 x,y,mask=pack([block],0,'cpu');torch.nn.functional.cross_entropy(b(input_ids=x,attention_mask=mask).logits.flatten(0,1),y.flatten(),reduction='sum').div(targets).backward()
checks['weighted_microbatch_gradient_equivalent']=all(torch.allclose(pa.grad,pb.grad,atol=1e-7,rtol=1e-4) for pa,pb in zip(a.parameters(),b.parameters()) if pa.requires_grad)
# Adapter + optimizer state resumes the exact tiny CPU update sequence.
from peft import get_peft_model_state_dict,set_peft_model_state_dict
import io
continuous=copy.deepcopy(model).train();partial=copy.deepcopy(model).train()
def optimizer(m):return torch.optim.AdamW([p for p in m.parameters() if p.requires_grad],lr=.001)
def take(m,o,n):
 for _ in range(n):o.zero_grad(set_to_none=True);m(ids,labels=ids).loss.backward();o.step()
co=optimizer(continuous);po=optimizer(partial);take(continuous,co,4);take(partial,po,2);buffer=io.BytesIO();torch.save({'adapter':get_peft_model_state_dict(partial),'optimizer':po.state_dict()},buffer);buffer.seek(0);saved=torch.load(buffer,weights_only=False);restored=copy.deepcopy(model).train();set_peft_model_state_dict(restored,saved['adapter']);ro=optimizer(restored);ro.load_state_dict(saved['optimizer']);take(restored,ro,2)
checks['adapter_optimizer_resume_exact']=all(torch.equal(pa,pb) for pa,pb in zip(continuous.parameters(),restored.parameters()))
class AsciiTok:
 eos_token_id=0
 def encode(self,text,add_special_tokens=False):return [ord(c)%100 for c in text]
records=[{'text':'Ab'},{'text':'abcabcabc'},{'text':'c'}]
serial=eval_texts(model,AsciiTok(),records,4,'cpu',batch_size=1);batched=eval_texts(model,AsciiTok(),records,4,'cpu',batch_size=8)
checks['batched_reference_loss_matches_serial']=abs(serial['bits_per_byte']-batched['bits_per_byte'])<1e-6 and serial['tokens']==batched['tokens'] and serial['top1_accuracy']==batched['top1_accuracy']
from transformers import PreTrainedTokenizerFast
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace
backend=Tokenizer(WordLevel({f'w{i}':i for i in range(101)},unk_token='w0'));backend.pre_tokenizer=Whitespace();tok=PreTrainedTokenizerFast(tokenizer_object=backend,unk_token='w0',pad_token='w0',bos_token='w1',eos_token='w2');tok.model_input_names=['input_ids','attention_mask']
ps=[{'prompt':'w3 w4'},{'prompt':'w5 w6 w7 w8 w9'},{'prompt':'w10'},{'prompt':'w11 w12 w13'}]
one=prompts_generate(model,tok,ps,'cpu',pieces=12,batch_size=1);many=prompts_generate(model,tok,ps,'cpu',pieces=12,batch_size=4)
checks['left_padded_greedy_generation_matches_serial']=all(a['ids']==b['ids'] for a,b in zip(one,many));checks['batched_chances_match_serial']=all(abs(x['probability']-y['probability'])<1e-6 for a,b in zip(one,many) for x,y in zip(a['pieces'],b['pieces']))
assert all(checks.values()),checks
write(args.output,{'status':'PASS','checks':checks,'uniform_fixture':m});print('PASS',len(checks),'independent numerical fixtures')

"""Our own small causal Transformer. Architecture only: no pretrained weights."""
import math
from types import SimpleNamespace
import torch
from torch import nn
from torch.nn import functional as F

CONFIG=dict(vocab_size=2048,width=128,layers=4,heads=4,context=256)

class Block(nn.Module):
    def __init__(self,width,heads):
        super().__init__();self.heads=heads
        self.norm1=nn.LayerNorm(width);self.qkv=nn.Linear(width,3*width)
        self.project=nn.Linear(width,width);self.norm2=nn.LayerNorm(width)
        self.ff=nn.Sequential(nn.Linear(width,4*width),nn.GELU(),nn.Linear(4*width,width))

    def forward(self,x,inspect=False):
        b,t,c=x.shape
        q,k,v=self.qkv(self.norm1(x)).chunk(3,-1)
        def split(a):return a.reshape(b,t,self.heads,c//self.heads).transpose(1,2)
        q,k,v=map(split,(q,k,v))
        if inspect:
            scores=q@k.transpose(-1,-2)/math.sqrt(c//self.heads)
            mask=torch.ones(t,t,device=x.device,dtype=torch.bool).triu(1)
            weights=scores.masked_fill(mask,-float('inf')).softmax(-1)
            mixed=weights@v
        else:
            weights=None;mixed=F.scaled_dot_product_attention(q,k,v,is_causal=True)
        x=x+self.project(mixed.transpose(1,2).reshape(b,t,c))
        return x+self.ff(self.norm2(x)),weights

class OurTransformer(nn.Module):
    def __init__(self,config=None):
        super().__init__();self.config=config or CONFIG
        c=self.config;self.embedding=nn.Embedding(c['vocab_size'],c['width'])
        self.position=nn.Embedding(c['context'],c['width'])
        self.blocks=nn.ModuleList([Block(c['width'],c['heads']) for _ in range(c['layers'])])
        self.norm=nn.LayerNorm(c['width'])
        self.apply(self.initialize)
        for name,p in self.named_parameters():
            if name.endswith('project.weight') or name.endswith('ff.2.weight'):
                nn.init.normal_(p,0,.02/math.sqrt(2*c['layers']))

    def initialize(self,module):
        if isinstance(module,(nn.Linear,nn.Embedding)):
            nn.init.normal_(module.weight,0,.02)
            if isinstance(module,nn.Linear) and module.bias is not None:nn.init.zeros_(module.bias)

    def get_input_embeddings(self):return self.embedding

    def forward(self,ids,output_attentions=False,output_hidden_states=False,use_cache=False):
        t=ids.shape[1]
        if t>self.config['context']:raise ValueError('Text exceeds this model’s short reading window.')
        x=self.embedding(ids)+self.position(torch.arange(t,device=ids.device))
        states=[x] if output_hidden_states else [];attentions=[]
        for block in self.blocks:
            x,a=block(x,output_attentions)
            if output_hidden_states:states.append(x)
            if output_attentions:attentions.append(a)
        x=self.norm(x)
        if output_hidden_states:states[-1]=x
        logits=F.linear(x,self.embedding.weight)
        return SimpleNamespace(logits=logits,hidden_states=states,attentions=attentions)

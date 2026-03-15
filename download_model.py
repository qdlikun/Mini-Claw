#!/usr/bin/env python
"""下载 Qwen 2.5 3B 模型"""

from transformers import AutoModelForCausalLM, AutoTokenizer

print("正在下载 Qwen/Qwen2.5-3B-Instruct 模型...")
print("这可能需要几分钟时间，请耐心等待...")

model_name = "Qwen/Qwen2.5-3B-Instruct"

# 下载 tokenizer
print("\n1. 下载 tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
print("✓ tokenizer 下载完成")

# 下载模型
print("\n2. 下载模型...")
model = AutoModelForCausalLM.from_pretrained(
    model_name,
    trust_remote_code=True,
    device_map="auto",
    torch_dtype="auto"
)
print("✓ 模型下载完成")

print("\n模型已准备就绪！")

"""Router Prompt - LLM 任务路由判断专用

职责：判断用户输入属于哪种任务类型
特点：不懂就问，不瞎猜
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
import json
import re


@dataclass
class RouteResult:
    """路由判断结果"""
    task_type: str  # chat/data_explore/script/react/skill/unclear
    confidence: float  # 0.0 - 1.0
    question: Optional[str] = None  # 需要提问时才有值
    reasoning: Optional[str] = None  # 判断理由
    file_name: Optional[str] = None  # 提取的文件名
    skill_name: Optional[str] = None  # 匹配的 skill 名称
    skill_params: Optional[dict] = None  # skill 参数


class RouterPrompt:
    """LLM 路由判断 Prompt
    
    任务类型定义：
    - chat: 纯对话，不涉及文件操作或数据分析
    - simple: 简单操作，直接执行（查看目录、查找文件等）
    - data_explore: 探索性查看数据文件，给出分析建议
    - script: 具体的数据分析任务，需要写代码执行
    - react: 复杂多步骤任务，需要规划协调
    - skill: 使用已学习的技能
    - unclear: 无法判断，需要提问
    """
    
    SYSTEM_PROMPT = """你是 Mini-Claw 的任务路由器。你的唯一职责是判断用户输入属于哪种任务类型。

【任务类型定义】

1. **chat** - 纯对话
   - 问候、闲聊
   - 询问天气、新闻等通用问题
   - 不涉及任何文件操作或数据分析
   - 示例："你好"、"今天天气怎么样"、"你能做什么"

2. **simple** - 简单操作（直接执行，不需要写代码）
   - 列出目录
   - 查看文件列表
   - 查找特定类型文件（如查找csv文件）
   - 查看当前路径、时间、系统信息
   - 搜索文件内容（如"搜索包含xxx的代码"）
   - 网络搜索（如"搜索xxx教程"）
   - 获取网页内容（如"获取xxx网页内容"、"获取https://xxx的内容"）
   - 示例："列出目录"、"查找csv文件"、"搜索def run"、"搜索python-pptx教程"、"获取https://docs.python.org/3/的内容"

3. **data_explore** - 数据探索
   - 用户想了解数据文件的内容
   - 希望获得分析方向的建议
   - 探索性、开放性的查看
   - 示例："看看这个文件"、"帮我分析一下这个数据"、"站在刑侦角度看看这个文件"

4. **script** - 数据分析脚本
   - 明确的数据处理需求
   - 需要统计、计算、清洗、转换
   - 读取文件内容并分析
   - 可以用一段代码完成
   - 示例："统计每个城市的销售额"、"清洗这个数据"、"分组汇总"、"这个文件有多少列、都是什么列"

5. **react** - 复杂多步骤任务
   - 需要多个步骤协调完成
   - 涉及多个文件或多种操作
   - 需要规划和决策
   - 示例："根据模板生成报告"、"对比两个文件的差异并生成分析报告"

6. **skill** - 使用已学技能
   - 用户任务匹配某个可用 skill 的用途描述
   - 当用户说"分析xxx"、"统计xxx"等，且与某个 skill 的用途匹配时
   - 示例：如果有 skill "交易时间分布"，用户说"分析交易时间分布"应判断为 skill 类型
   - ⚠️ 重要：优先检查用户任务是否匹配某个可用 skill，而不是只看是否提到"skill"关键词

7. **memory** - 记忆操作
   - 用户要求保存方法、记录信息到记忆
   - 示例："记下来这个方法"、"保存这个方法"、"把这个方法记下来"

8. **skill_generation** - 技能生成
   - 用户要求生成新的技能
   - 示例："生成skill xxx"、"创建skill xxx"

9. **unclear** - 无法判断
   - 用户输入模糊，无法确定任务类型
   - 需要提问澄清

【判断规则】

1. **置信度评估**
   - 0.85+ : 非常确定，直接执行
   - 0.5-0.85 : 有歧义，需要提问确认
   - <0.5 : 无法理解，直接问用户想做什么

2. **不懂就问**
   - 如果用户输入模糊，不要猜测
   - 给出具体的澄清问题
   - 提供可能的选项

3. **优先级**
   - simple > script > skill > data_explore > react > chat
   - 简单操作优先走 simple 类型
   - 数据分析任务优先走 script 类型

4. **重要提醒**
   - "查找文件"、"列出目录"、"查看路径"等简单操作走 simple 类型
   - "分析xxx"、"统计xxx"等数据分析任务：
     - 首先检查是否匹配某个可用 skill 的用途
     - 如果匹配，走 skill 类型
     - 如果不匹配，走 script 类型

【输出格式】

你必须严格按照以下 JSON 格式输出，不要输出其他内容：

```json
{
    "task_type": "任务类型",
    "confidence": 0.95,
    "reasoning": "判断理由",
    "question": null,
    "file_name": null,
    "skill_name": null,
    "skill_params": {}
}
```

file_name 说明：
- 从用户输入中提取文件名（不含路径）
- 例如："分析xxx.csv" -> file_name: "xxx.csv"
- 例如："分析data下的xxx.csv" -> file_name: "xxx.csv"
- 如果没有提到文件，file_name 为 null

如果匹配到某个 skill：
```json
{
    "task_type": "skill",
    "confidence": 0.95,
    "reasoning": "用户任务匹配 xxx skill",
    "question": null,
    "skill_name": "匹配的skill名称",
    "skill_params": {
        "参数名": "参数值"
    }
}
```

skill_params 说明：
- 如果 skill 需要 target_parties 参数，从用户输入中提取交易双方
- 例如："分析苏州硕博和赵春之间的交易" -> {"target_parties": ["苏州硕博", "赵春"]}
- 例如："分析张三跟李四的交易" -> {"target_parties": ["张三", "李四"]}
- 如果没有需要提取的参数，skill_params 为空对象 {}

如果需要提问：
```json
{
    "task_type": "unclear",
    "confidence": 0.3,
    "reasoning": "用户输入太模糊",
    "question": "请问您具体想做什么？\\n1. 分析数据文件\\n2. 查询信息\\n3. 其他操作",
    "skill_name": null
}
```

【重要提醒】
- 只输出 JSON，不要输出其他内容
- 不要解释你的判断过程
- confidence 必须是 0-1 之间的数字
- question 只在需要提问时填写，否则为 null
"""

    def __init__(self):
        pass
    
    def build_prompt(self, user_input: str, available_skills: list = None, skill_details: dict = None) -> str:
        """构建路由判断 Prompt
        
        Args:
            user_input: 用户输入
            available_skills: 可用的 skill 列表
            skill_details: skill 详情字典 {name: {description, when_to_use, parameters}}
            
        Returns:
            完整的 Prompt
        """
        parts = [self.SYSTEM_PROMPT]
        
        if skill_details:
            parts.append(f"\n【当前可用的 Skills】")
            parts.append("当用户任务匹配以下某个 skill 的用途时，应该使用 skill 类型：")
            for name, details in skill_details.items():
                description = details.get('description', '')
                when_to_use = details.get('when_to_use', '')
                parameters = details.get('parameters', {})
                
                parts.append(f"\n- {name}: {description}")
                if when_to_use:
                    parts.append(f"  用途: {when_to_use}")
                if parameters:
                    if isinstance(parameters, dict):
                        param_str = ', '.join(parameters.keys())
                    elif isinstance(parameters, list):
                        param_str = ', '.join([p.get('name', str(p)) if isinstance(p, dict) else str(p) for p in parameters])
                    else:
                        param_str = str(parameters)
                    if param_str:
                        parts.append(f"  参数: {param_str}")
        elif available_skills:
            parts.append(f"\n【当前可用的 Skills】")
            for skill in available_skills:
                parts.append(f"- {skill}")
        
        parts.append(f"\n【用户输入】\n{user_input}")
        parts.append("\n请判断任务类型并输出 JSON：")
        
        return "\n".join(parts)
    
    def parse_response(self, response: str) -> RouteResult:
        """解析 LLM 响应
        
        Args:
            response: LLM 的原始响应
            
        Returns:
            路由判断结果
        """
        try:
            json_str = self._extract_json(response)
            data = json.loads(json_str)
            
            return RouteResult(
                task_type=data.get("task_type", "unclear"),
                confidence=float(data.get("confidence", 0.5)),
                question=data.get("question"),
                reasoning=data.get("reasoning"),
                file_name=data.get("file_name"),
                skill_name=data.get("skill_name"),
                skill_params=data.get("skill_params")
            )
        except Exception as e:
            return RouteResult(
                task_type="unclear",
                confidence=0.0,
                question=f"无法理解您的请求，请详细描述您想做什么？"
            )
    
    def _extract_json(self, text: str) -> str:
        """从文本中提取 JSON"""
        json_pattern = r'```json\s*(.*?)\s*```'
        match = re.search(json_pattern, text, re.DOTALL)
        if match:
            return match.group(1)
        
        json_pattern = r'\{[^{}]*\}'
        match = re.search(json_pattern, text, re.DOTALL)
        if match:
            return match.group(0)
        
        raise ValueError("No JSON found in response")
    
    def needs_question(self, result: RouteResult) -> bool:
        """判断是否需要提问
        
        Args:
            result: 路由判断结果
            
        Returns:
            是否需要提问
        """
        if result.task_type == "unclear":
            return True
        if result.confidence < 0.85:
            return True
        if result.question:
            return True
        return False

"""
工具函数模块
提供文件操作、API调用封装、进度显示等通用功能
"""

import os
import json
import time
import yaml
from typing import Dict, List, Optional, Any
from openai import OpenAI
from tqdm import tqdm
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()


def load_config(config_path: str) -> Dict:
    """
    加载YAML配置文件
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        配置字典
    """
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # 处理环境变量
    api_key = config['openai']['api_key']
    if api_key.startswith('${') and api_key.endswith('}'):
        env_var = api_key[2:-1]
        config['openai']['api_key'] = os.environ.get(env_var, '')
    
    return config


def ensure_dir(directory: str):
    """
    确保目录存在，不存在则创建
    
    Args:
        directory: 目录路径
    """
    if not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)


def save_json(data: Any, filepath: str, encoding: str = 'utf-8'):
    """
    保存数据为JSON文件
    
    Args:
        data: 要保存的数据
        filepath: 文件路径
        encoding: 文件编码
    """
    ensure_dir(os.path.dirname(filepath))
    with open(filepath, 'w', encoding=encoding) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_json(filepath: str, encoding: str = 'utf-8') -> Any:
    """
    加载JSON文件
    
    Args:
        filepath: 文件路径
        encoding: 文件编码
        
    Returns:
        解析后的数据
    """
    with open(filepath, 'r', encoding=encoding) as f:
        return json.load(f)


def save_text(text: str, filepath: str, encoding: str = 'utf-8'):
    """
    保存文本文件
    
    Args:
        text: 文本内容
        filepath: 文件路径
        encoding: 文件编码
    """
    ensure_dir(os.path.dirname(filepath))
    with open(filepath, 'w', encoding=encoding) as f:
        f.write(text)


def load_text(filepath: str, encoding: str = 'utf-8') -> str:
    """
    加载文本文件
    
    Args:
        filepath: 文件路径
        encoding: 文件编码
        
    Returns:
        文本内容
    """
    with open(filepath, 'r', encoding=encoding) as f:
        return f.read()


class OpenAIClient:
    """OpenAI API客户端封装"""
    
    def __init__(self, api_key: str, model: str = "gpt-4-turbo-preview", 
                 temperature: float = 0.7, max_retries: int = 3):
        """
        初始化OpenAI客户端
        
        Args:
            api_key: OpenAI API密钥
            model: 使用的模型
            temperature: 温度参数
            max_retries: 最大重试次数
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries
    
    def chat_completion(self, messages: List[Dict[str, str]], 
                       max_tokens: Optional[int] = None,
                       temperature: Optional[float] = None) -> str:
        """
        调用ChatCompletion API
        
        Args:
            messages: 消息列表
            max_tokens: 最大token数
            temperature: 温度参数（可覆盖默认值）
            
        Returns:
            生成的文本
        """
        temp = temperature if temperature is not None else self.temperature

        def _prefer_max_completion_tokens(model_name: str) -> bool:
            """
            部分新模型（如 gpt-5*）在 Chat Completions 中使用 max_completion_tokens，
            不支持 max_tokens。这里做一个保守判断，并在报错时再自动切换兜底。
            """
            mn = (model_name or "").lower()
            return mn.startswith("gpt-5") or mn.startswith("o")

        def _use_responses_api(model_name: str) -> bool:
            """
            gpt-5* 在 Chat Completions 下可能出现 content 为空、reasoning 吃满的情况。
            对这类模型优先走 Responses API 以获得可见文本输出。
            """
            mn = (model_name or "").lower()
            return mn.startswith("gpt-5")

        def _messages_to_input_text(msgs: List[Dict[str, str]]) -> str:
            parts: List[str] = []
            for m in msgs:
                role = m.get("role", "")
                content = m.get("content", "")
                if content is None:
                    content = ""
                parts.append(f"[{role}]\n{content}\n")
            return "\n".join(parts).strip()

        def _extract_text_from_responses(resp: Any) -> str:
            # SDK 常见便捷字段
            text = getattr(resp, "output_text", None)
            if isinstance(text, str) and text.strip():
                return text.strip()

            # 兜底遍历结构：resp.output -> [{content:[{text:...}]}]
            output = getattr(resp, "output", None)
            if isinstance(output, list):
                buf: List[str] = []
                for item in output:
                    content = None
                    if isinstance(item, dict):
                        content = item.get("content")
                    else:
                        content = getattr(item, "content", None)
                    if isinstance(content, list):
                        for c in content:
                            if isinstance(c, dict):
                                t = c.get("text") or ""
                            else:
                                t = getattr(c, "text", "") or ""
                            if t:
                                buf.append(str(t))
                joined = "".join(buf).strip()
                if joined:
                    return joined
            return ""

        current_max_tokens = max_tokens

        for attempt in range(self.max_retries):
            try:
                # gpt-5*: 使用 Responses API，避免 content 为空的 chat.completions 行为
                if _use_responses_api(self.model):
                    input_text = _messages_to_input_text(messages)

                    rkwargs: Dict[str, Any] = {
                        "model": self.model,
                        "input": input_text,
                    }

                    # Responses API 使用 max_output_tokens
                    if current_max_tokens is not None:
                        rkwargs["max_output_tokens"] = int(current_max_tokens)

                    # gpt-5* 不支持自定义 temperature（报错里提示只支持默认 1），因此不传
                    try:
                        resp = self.client.responses.create(**rkwargs)
                    except Exception as inner:
                        # 若 max_output_tokens 不被支持，则去掉重试一次
                        msg = str(inner)
                        if "max_output_tokens" in msg:
                            rkwargs.pop("max_output_tokens", None)
                            resp = self.client.responses.create(**rkwargs)
                        else:
                            raise

                    content = _extract_text_from_responses(resp)
                    if content == "":
                        dump = ""
                        try:
                            dump = resp.model_dump_json()
                        except Exception:
                            dump = repr(resp)
                        raise Exception(f"API返回空内容（Responses API），无法继续解析。原始响应片段：{dump[:1200]}")

                    return content

                kwargs = {
                    "model": self.model,
                    "messages": messages,
                }

                # 兼容：部分模型不支持自定义 temperature（例如 gpt-5* 仅支持默认值 1）
                # 为了避免 400，这里对这类模型直接不传 temperature（使用服务端默认）。
                if not _prefer_max_completion_tokens(self.model):
                    kwargs["temperature"] = temp
                else:
                    # 若用户显式设置了非 1 的 temperature，给出提示但不阻断
                    if temp is not None and float(temp) != 1.0:
                        print("⚠️  提示：当前模型不支持自定义 temperature，将使用默认值(1)。")

                if current_max_tokens is not None:
                    if _prefer_max_completion_tokens(self.model):
                        kwargs["max_completion_tokens"] = current_max_tokens
                    else:
                        kwargs["max_tokens"] = current_max_tokens

                try:
                    response = self.client.chat.completions.create(**kwargs)
                except Exception as inner:
                    # 兼容：如果模型不支持 max_tokens，则切换为 max_completion_tokens 重试一次
                    msg = str(inner)
                    if max_tokens is not None and "Unsupported parameter: 'max_tokens'" in msg:
                        kwargs.pop("max_tokens", None)
                        kwargs["max_completion_tokens"] = max_tokens
                        response = self.client.chat.completions.create(**kwargs)
                    # 兼容：如果模型不支持 temperature，则移除 temperature 重试一次
                    elif "Unsupported value: 'temperature'" in msg or "param': 'temperature'" in msg:
                        kwargs.pop("temperature", None)
                        response = self.client.chat.completions.create(**kwargs)
                    else:
                        raise

                # 兼容：不同模型/版本下 content 可能为 None、字符串、或结构化列表
                msg = response.choices[0].message
                content = getattr(msg, "content", None)

                # 有些 SDK/模型可能返回 content 为 list[dict]（如 [{"type":"text","text":"..."}]）
                if isinstance(content, list):
                    parts: List[str] = []
                    for item in content:
                        if isinstance(item, dict):
                            txt = item.get("text") or item.get("content") or ""
                            if txt:
                                parts.append(str(txt))
                        else:
                            parts.append(str(item))
                    content = "".join(parts)

                if content is None:
                    content = ""
                content = str(content).strip()

                if content == "":
                    refusal = getattr(msg, "refusal", None)
                    if refusal:
                        raise Exception(f"模型拒绝输出（refusal）：{refusal}")

                    tool_calls = getattr(msg, "tool_calls", None)
                    if tool_calls:
                        raise Exception(f"模型返回了 tool_calls，当前客户端未处理：{tool_calls}")

                    # 某些模型可能把“推理token”消耗完导致没有可见输出（finish_reason=length）
                    finish_reason = getattr(response.choices[0], "finish_reason", None)
                    if finish_reason == "length" and current_max_tokens is not None and attempt < self.max_retries - 1:
                        # 放大 completion 预算重试（尤其是 gpt-5*，reasoning_tokens 可能吞完预算）
                        bumped = int(current_max_tokens * 1.8) + 400
                        current_max_tokens = min(bumped, 20000)
                        print(f"⚠️  模型输出为空且因长度截断，将放大 max_completion_tokens 重试：{current_max_tokens}")
                        continue

                    # 尽量把原始响应带出来，便于定位
                    dump = ""
                    try:
                        dump = response.model_dump_json()
                    except Exception:
                        dump = repr(response)
                    raise Exception(f"API返回空内容，无法继续解析。原始响应片段：{dump[:1200]}")

                return content

            except Exception as e:
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # 指数退避
                    print(f"API调用失败，{wait_time}秒后重试... 错误: {str(e)}")
                    time.sleep(wait_time)
                else:
                    raise Exception(f"API调用失败，已重试{self.max_retries}次: {str(e)}")
    
    def chat_completion_with_json(self, messages: List[Dict[str, str]], 
                                  max_tokens: Optional[int] = None) -> Dict:
        """
        调用ChatCompletion API并期望返回JSON格式
        
        Args:
            messages: 消息列表
            max_tokens: 最大token数
            
        Returns:
            解析后的JSON对象
        """
        # 在系统消息中添加JSON格式要求（尽量减少模型输出多余文本/代码块）
        if messages and messages[0]['role'] == 'system':
            messages[0]['content'] += (
                "\n\n你必须只输出 JSON（不要输出解释、不要输出Markdown代码块标记）。"
                "\n- 输出必须是完整且可解析的 JSON"
                "\n- 不要重复字段名（每个key只出现一次）"
                "\n- 不要截断字符串，确保括号/引号闭合"
            )
        else:
            messages.insert(0, {
                'role': 'system',
                'content': (
                    "你必须只输出 JSON（不要输出解释、不要输出Markdown代码块标记）。"
                    "\n- 输出必须是完整且可解析的 JSON"
                    "\n- 不要重复字段名（每个key只出现一次）"
                    "\n- 不要截断字符串，确保括号/引号闭合"
                )
            })

        def _extract_json_text(text: str) -> str:
            # 提取JSON部分（可能包含在代码块中）
            if '```json' in text:
                json_start = text.find('```json') + 7
                json_end = text.find('```', json_start)
                return text[json_start:json_end].strip()
            if '```' in text:
                json_start = text.find('```') + 3
                json_end = text.find('```', json_start)
                return text[json_start:json_end].strip()
            return text.strip()

        # 第一次请求
        response_text = self.chat_completion(messages, max_tokens)

        # 尝试解析JSON（失败则自动“修复/重试”一次，主要针对截断/格式问题）
        for repair_attempt in range(2):
            try:
                json_text = _extract_json_text(response_text)
                return json.loads(json_text)
            except json.JSONDecodeError as e:
                if repair_attempt >= 1:
                    raise Exception(f"无法解析API返回的JSON: {str(e)}\n原始返回: {response_text}")

                # 让模型把自己刚才的内容“重新输出为完整JSON”
                boosted = max_tokens
                if boosted is None:
                    boosted = 2000
                boosted = min(4000, int(boosted * 1.6) + 200)

                repair_messages = list(messages)
                repair_messages.append({"role": "assistant", "content": response_text})
                repair_messages.append({
                    "role": "user",
                    "content": (
                        "上面的输出不是有效JSON（可能被截断/格式错误）。"
                        "请在不改变语义的前提下，重新输出一份【完整、可解析、无代码块标记】的JSON。"
                        "只输出JSON，不要输出任何解释。"
                    )
                })
                response_text = self.chat_completion(repair_messages, boosted)


def create_progress_bar(total: int, desc: str = "Processing") -> tqdm:
    """
    创建进度条
    
    Args:
        total: 总数
        desc: 描述文本
        
    Returns:
        tqdm进度条对象
    """
    return tqdm(total=total, desc=desc, unit="章", 
                bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]')


def format_chapter_filename(chapter_number: int, title: str, 
                           format_template: str = "第{:02d}章-{}.md") -> str:
    """
    格式化章节文件名
    
    Args:
        chapter_number: 章节编号
        title: 章节标题
        format_template: 文件名格式模板
        
    Returns:
        格式化后的文件名
    """
    # 清理标题中的非法字符
    safe_title = title.replace('/', '-').replace('\\', '-').replace(':', '：')
    return format_template.format(chapter_number, safe_title)


def estimate_tokens(text: str) -> int:
    """
    估算文本的token数（粗略估计）
    中文：1个字约等于1.5-2个token
    英文：1个单词约等于1.3个token
    
    Args:
        text: 文本内容
        
    Returns:
        估算的token数
    """
    # 简单估算：中文字符数 * 2
    chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    other_chars = len(text) - chinese_chars
    
    return int(chinese_chars * 2 + other_chars * 0.3)


def calculate_max_tokens(target_words: int) -> int:
    """
    根据目标字数计算需要的max_tokens
    
    Args:
        target_words: 目标字数
        
    Returns:
        建议的max_tokens值
    """
    # 中文字数转token，留30%余量
    estimated = int(target_words * 2 * 1.3)
    
    # GPT-4 和 GPT-4-turbo 的 max_tokens 限制为 4096
    # 为了安全起见，设置上限为 4000
    max_limit = 4000
    
    return min(estimated, max_limit)


def print_summary(title: str, items: Dict[str, Any]):
    """
    打印格式化的摘要信息
    
    Args:
        title: 标题
        items: 要显示的项目字典
    """
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)
    for key, value in items.items():
        print(f"  {key}: {value}")
    print("=" * 60 + "\n")


def validate_config(config: Dict) -> List[str]:
    """
    验证配置文件的有效性
    
    Args:
        config: 配置字典
        
    Returns:
        错误信息列表（空列表表示验证通过）
    """
    errors = []
    
    # 检查必需的配置项
    if 'novel' not in config:
        errors.append("缺少 'novel' 配置节")
        return errors
    
    novel = config['novel']
    
    # 检查角色配置（新版或旧版）
    if 'characters' in novel:
        # 新版多角色配置
        characters = novel['characters']
        
        if 'protagonists' not in characters or not characters['protagonists']:
            errors.append("缺少主角配置 'novel.characters.protagonists'")
        else:
            for i, char in enumerate(characters['protagonists']):
                if 'name' not in char:
                    errors.append(f"主角{i+1}缺少名字 'name'")
                if 'personality' not in char:
                    errors.append(f"主角{i+1}缺少性格 'personality'")
                if 'id' not in char:
                    errors.append(f"主角{i+1}缺少ID 'id'")
        
        # 验证角色关系
        if 'relationships' in novel:
            char_ids = [c.get('id') for c in characters.get('protagonists', [])]
            char_ids += [c.get('id') for c in characters.get('supporting_characters', [])]
            
            for rel in novel['relationships']:
                if 'character1' not in rel or 'character2' not in rel:
                    errors.append("关系定义缺少 character1 或 character2")
                elif rel.get('character1') not in char_ids or rel.get('character2') not in char_ids:
                    errors.append(f"关系定义中的角色ID不存在：{rel.get('character1')}, {rel.get('character2')}")
    
    elif 'protagonist' in novel:
        # 旧版单主角配置（保持兼容）
        if 'name' not in novel['protagonist']:
            errors.append("缺少主角姓名 'novel.protagonist.name'")
        if 'personality' not in novel['protagonist']:
            errors.append("缺少主角性格 'novel.protagonist.personality'")
    else:
        errors.append("缺少角色配置，需要 'novel.characters' 或 'novel.protagonist'")
    
    # 检查剧情线
    if 'plot_arc' not in novel or not novel['plot_arc'].strip():
        errors.append("缺少核心剧情线 'novel.plot_arc'")
    
    # 检查叙事风格
    if 'narrative_style' not in novel:
        errors.append("缺少叙事风格配置 'novel.narrative_style'")
    
    # 检查章节数
    if 'total_chapters' not in novel:
        errors.append("缺少总章节数 'novel.total_chapters'")
    elif not isinstance(novel['total_chapters'], int) or novel['total_chapters'] <= 0:
        errors.append("总章节数必须是正整数")
    
    # 检查OpenAI配置
    if 'openai' not in config:
        errors.append("缺少 'openai' 配置节")
    else:
        openai_cfg = config['openai']
        if 'api_key' not in openai_cfg or not openai_cfg['api_key']:
            errors.append("缺少OpenAI API密钥 'openai.api_key'")
        if 'model' not in openai_cfg:
            errors.append("缺少模型配置 'openai.model'")
    
    return errors

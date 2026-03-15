"""向量搜索工具模块

提供基于 sentence-transformers 的向量搜索功能
用于任务路由和文件路径匹配
"""

import numpy as np
from typing import List, Tuple, Optional
from sentence_transformers import SentenceTransformer


class VectorSearch:
    """向量搜索引擎
    
    使用 sentence-transformers 将文本转换为向量，
    通过余弦相似度进行搜索匹配
    """
    
    def __init__(self, model_name: str = 'paraphrase-multilingual-MiniLM-L12-v2'):
        """初始化向量搜索引擎
        
        Args:
            model_name: 使用的 sentence-transformers 模型名称
                       默认使用多语言模型，支持中文
        """
        self.model = SentenceTransformer(model_name)
        self.documents: List[str] = []
        self.embeddings: Optional[np.ndarray] = None
        self.metadata: List[dict] = []
    
    def add_documents(self, documents: List[str], metadata: Optional[List[dict]] = None):
        """添加文档到索引
        
        Args:
            documents: 文档文本列表
            metadata: 每个文档的元数据（可选）
        """
        if not documents:
            return
        
        # 编码文档
        new_embeddings = self.model.encode(documents, convert_to_numpy=True)
        
        # 添加到索引
        self.documents.extend(documents)
        
        if self.embeddings is None:
            self.embeddings = new_embeddings
        else:
            self.embeddings = np.vstack([self.embeddings, new_embeddings])
        
        if metadata:
            self.metadata.extend(metadata)
        else:
            self.metadata.extend([{} for _ in documents])
    
    def search(self, query: str, top_k: int = 3) -> List[Tuple[str, float, dict]]:
        """搜索最相似的文档
        
        Args:
            query: 查询文本
            top_k: 返回最相似的 top_k 个结果
            
        Returns:
            列表，每个元素为 (文档, 相似度分数, 元数据)
        """
        if self.embeddings is None or len(self.documents) == 0:
            return []
        
        # 编码查询
        query_embedding = self.model.encode([query], convert_to_numpy=True)
        
        # 计算余弦相似度
        similarities = self._cosine_similarity(query_embedding, self.embeddings)[0]
        
        # 获取 top_k 个最相似的
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            results.append((
                self.documents[idx],
                float(similarities[idx]),
                self.metadata[idx] if idx < len(self.metadata) else {}
            ))
        
        return results
    
    def search_with_threshold(
        self, 
        query: str, 
        threshold: float = 0.8, 
        top_k: int = 3
    ) -> List[Tuple[str, float, dict]]:
        """带阈值的搜索
        
        Args:
            query: 查询文本
            threshold: 相似度阈值，低于此值的结果会被过滤
            top_k: 返回最相似的 top_k 个结果
            
        Returns:
            列表，每个元素为 (文档, 相似度分数, 元数据)
        """
        results = self.search(query, top_k=top_k)
        return [(doc, score, meta) for doc, score, meta in results if score >= threshold]
    
    def get_best_match(self, query: str) -> Optional[Tuple[str, float, dict]]:
        """获取最佳匹配
        
        Args:
            query: 查询文本
            
        Returns:
            (文档, 相似度分数, 元数据) 或 None
        """
        results = self.search(query, top_k=1)
        return results[0] if results else None
    
    def clear(self):
        """清空索引"""
        self.documents = []
        self.embeddings = None
        self.metadata = []
    
    @staticmethod
    def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        """计算余弦相似度
        
        Args:
            a: 查询向量 (1, dim) 或 (n, dim)
            b: 文档向量 (m, dim)
            
        Returns:
            相似度矩阵 (n, m)
        """
        # 归一化
        a_norm = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-8)
        b_norm = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-8)
        
        # 计算相似度
        return np.dot(a_norm, b_norm.T)


class TaskTypeVectorRouter:
    """基于向量搜索的任务类型路由器
    
    使用示例句子训练向量搜索模型，
    通过相似度匹配判断用户输入的任务类型
    """
    
    # 示例句子数据集
    TRAINING_DATA = {
        'chat': [
            "你是谁",
            "你好",
            "在吗",
            "你能做什么",
            "介绍一下自己",
            "有什么功能",
            "帮助",
            "怎么用",
            "hello",
            "hi",
            "你是谁啊",
            "你是机器人吗",
        ],
        'simple': [
            "列出文件",
            "查看目录",
            "显示文件列表",
            "有哪些文件",
            "看看工作区",
            "列出工作目录",
            "查看文件",
            "读取文件内容",
            "打开文件看看",
            "显示目录结构",
            "tree",
            "ls",
            "dir",
        ],
        'script': [
            "分析一下",
            "看看这个",
            "帮我处理",
            "分析数据",
            "统计csv",
            "生成报表",
            "计算数据",
            "处理这个文件",
            "分析一下数据",
            "统计一下",
            "生成报告",
            "转换格式",
            "处理excel",
            "分析json",
            "数据可视化",
        ],
        'agent': [
            "综合分析",
            "深度挖掘",
            "多步骤分析",
            "完整分析报告",
            "详细分析并生成报告",
            "根据数据生成完整报告",
            "分析并可视化",
            "深度分析数据",
            "全面分析",
            "系统性分析",
        ],
        'skill': [
            "使用文件操作skill",
            "执行数据分析skill",
            "调用代码执行skill",
            "用skill处理",
            "使用skill",
            "执行skill",
            "调用skill",
            "skill分析",
            "skill处理",
        ],
    }
    
    def __init__(self):
        """初始化任务类型路由器"""
        self.vector_search = VectorSearch()
        self._init_training_data()
    
    def _init_training_data(self):
        """初始化训练数据"""
        documents = []
        metadata = []
        
        for task_type, examples in self.TRAINING_DATA.items():
            for example in examples:
                documents.append(example)
                metadata.append({'task_type': task_type})
        
        self.vector_search.add_documents(documents, metadata)
    
    def route(self, query: str) -> Tuple[str, float, str]:
        """判断任务类型
        
        Args:
            query: 用户输入
            
        Returns:
            (task_type, confidence, reasoning)
        """
        # 搜索最相似的示例
        results = self.vector_search.search(query, top_k=3)
        
        if not results:
            return 'agent', 0.5, '没有匹配到任何示例，默认使用agent模式'
        
        # 统计各类型的相似度得分
        type_scores: dict = {}
        for doc, score, meta in results:
            task_type = meta.get('task_type', 'agent')
            if task_type not in type_scores:
                type_scores[task_type] = []
            type_scores[task_type].append(score)
        
        # 计算每种类型的平均得分
        type_avg_scores = {
            task_type: sum(scores) / len(scores)
            for task_type, scores in type_scores.items()
        }
        
        # 选择得分最高的类型
        best_type = max(type_avg_scores, key=type_avg_scores.get)
        best_score = type_avg_scores[best_type]
        
        # 生成理由
        reasoning = f"最匹配的示例: '{results[0][0]}' (相似度: {results[0][1]:.3f})"
        
        return best_type, best_score, reasoning


class FilePathVectorMatcher:
    """基于向量搜索的文件路径匹配器
    
    扫描 workspace 目录，使用向量搜索匹配用户描述和文件名
    """
    
    def __init__(self, model_name: str = 'paraphrase-multilingual-MiniLM-L12-v2'):
        """初始化文件路径匹配器
        
        Args:
            model_name: 使用的 sentence-transformers 模型名称
        """
        self.model = SentenceTransformer(model_name)
        self.file_paths: List[str] = []
        self.file_names: List[str] = []
        self.embeddings: Optional[np.ndarray] = None
    
    def scan_directory(self, root_path: str, exclude_patterns: Optional[List[str]] = None):
        """扫描目录并建立索引
        
        Args:
            root_path: 根目录路径
            exclude_patterns: 排除的文件模式列表（如 ['*.tmp', '__pycache__']）
        """
        import os
        import fnmatch
        
        if exclude_patterns is None:
            exclude_patterns = ['*.tmp', '*.pyc', '__pycache__', '.git', '.env', 'node_modules']
        
        self.file_paths = []
        self.file_names = []
        
        for dirpath, dirnames, filenames in os.walk(root_path):
            # 过滤掉排除的目录
            dirnames[:] = [
                d for d in dirnames 
                if not any(fnmatch.fnmatch(d, pattern) for pattern in exclude_patterns)
            ]
            
            for filename in filenames:
                # 检查是否匹配排除模式
                if any(fnmatch.fnmatch(filename, pattern) for pattern in exclude_patterns):
                    continue
                
                full_path = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(full_path, root_path)
                
                self.file_paths.append(full_path)
                # 使用文件名和相对路径作为搜索文本
                self.file_names.append(f"{filename} ({rel_path})")
        
        # 编码文件名
        if self.file_names:
            self.embeddings = self.model.encode(self.file_names, convert_to_numpy=True)
        
        print(f"📁 扫描完成: 找到 {len(self.file_paths)} 个文件")
    
    def find_file(
        self, 
        description: str, 
        threshold: float = 0.8, 
        top_k: int = 3
    ) -> Tuple[Optional[str], List[Tuple[str, float]]]:
        """根据描述查找文件
        
        Args:
            description: 用户描述（如"分析支付宝流水"）
            threshold: 相似度阈值
            top_k: 返回最相似的 top_k 个结果
            
        Returns:
            (最佳匹配文件路径, [(文件名, 相似度), ...])
            如果没有超过阈值的匹配，返回 (None, 候选列表)
        """
        if self.embeddings is None or len(self.file_paths) == 0:
            return None, []
        
        # 编码查询
        query_embedding = self.model.encode([description], convert_to_numpy=True)
        
        # 计算相似度
        a_norm = query_embedding / (np.linalg.norm(query_embedding, axis=1, keepdims=True) + 1e-8)
        b_norm = self.embeddings / (np.linalg.norm(self.embeddings, axis=1, keepdims=True) + 1e-8)
        similarities = np.dot(a_norm, b_norm.T)[0]
        
        # 获取 top_k
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            results.append((self.file_paths[idx], float(similarities[idx])))
        
        # 检查是否有超过阈值的
        if results and results[0][1] >= threshold:
            return results[0][0], results
        else:
            return None, results
    
    def refresh(self, root_path: str, exclude_patterns: Optional[List[str]] = None):
        """刷新文件索引
        
        Args:
            root_path: 根目录路径
            exclude_patterns: 排除的文件模式列表
        """
        self.file_paths = []
        self.file_names = []
        self.embeddings = None
        self.scan_directory(root_path, exclude_patterns)

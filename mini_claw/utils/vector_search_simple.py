"""简化的向量搜索工具模块（不依赖sentence-transformers）

使用简单的词袋模型和TF-IDF进行向量搜索
用于任务路由和文件路径匹配
"""

import re
import math
from typing import List, Tuple, Optional, Dict
from collections import Counter


class SimpleVectorizer:
    """简单的文本向量化器（基于词袋模型）"""
    
    def __init__(self):
        self.vocab: Dict[str, int] = {}
        self.idf: Dict[str, float] = {}
    
    def _tokenize(self, text: str) -> List[str]:
        """分词（支持中英文）- 改进版"""
        # 转换为小写
        text = text.lower()
        tokens = []
        
        # 1. 提取中文词汇（2-4个字符）
        for i in range(len(text)):
            for length in range(2, 5):
                if i + length <= len(text):
                    substr = text[i:i+length]
                    if all('\u4e00' <= c <= '\u9fff' for c in substr):
                        tokens.append(substr)
        
        # 2. 提取英文单词（包括下划线连接的词）
        words = re.findall(r'[a-z_]+', text)
        tokens.extend(words)
        
        # 3. 提取文件扩展名
        ext_patterns = re.findall(r'\.\w+', text)
        tokens.extend(ext_patterns)
        
        # 4. 添加单字（中文）
        for char in text:
            if '\u4e00' <= char <= '\u9fff':
                tokens.append(char)
        
        # 5. 添加n-gram（2-gram）用于捕获局部特征
        for i in range(len(text) - 1):
            bigram = text[i:i+2]
            if any('\u4e00' <= c <= '\u9fff' for c in bigram):
                tokens.append(bigram)
        
        # 6. 提取数字
        numbers = re.findall(r'\d+', text)
        tokens.extend(numbers)
        
        return tokens
    
    def fit(self, documents: List[str]):
        """拟合向量化器"""
        # 构建词汇表
        doc_tokens = []
        for doc in documents:
            tokens = self._tokenize(doc)
            doc_tokens.append(tokens)
            for token in tokens:
                if token not in self.vocab:
                    self.vocab[token] = len(self.vocab)
        
        # 计算IDF
        n_docs = len(documents)
        for token in self.vocab:
            doc_count = sum(1 for tokens in doc_tokens if token in tokens)
            self.idf[token] = math.log((n_docs + 1) / (doc_count + 1)) + 1
    
    def transform(self, documents: List[str]) -> List[List[float]]:
        """转换文档为向量"""
        vectors = []
        for doc in documents:
            tokens = self._tokenize(doc)
            token_counts = Counter(tokens)
            
            vector = [0.0] * len(self.vocab)
            for token, count in token_counts.items():
                if token in self.vocab:
                    idx = self.vocab[token]
                    # TF-IDF
                    tf = 1 + math.log(count) if count > 0 else 0
                    vector[idx] = tf * self.idf.get(token, 1)
            
            # L2归一化
            norm = math.sqrt(sum(x**2 for x in vector))
            if norm > 0:
                vector = [x / norm for x in vector]
            
            vectors.append(vector)
        
        return vectors
    
    def fit_transform(self, documents: List[str]) -> List[List[float]]:
        """拟合并转换"""
        self.fit(documents)
        return self.transform(documents)


class VectorSearch:
    """向量搜索引擎（简化版）"""
    
    def __init__(self):
        self.vectorizer = SimpleVectorizer()
        self.documents: List[str] = []
        self.embeddings: List[List[float]] = []
        self.metadata: List[dict] = []
    
    def add_documents(self, documents: List[str], metadata: Optional[List[dict]] = None):
        """添加文档到索引"""
        if not documents:
            return
        
        # 重新拟合所有文档
        all_docs = self.documents + documents
        self.vectorizer = SimpleVectorizer()
        self.embeddings = self.vectorizer.fit_transform(all_docs)
        
        # 更新文档列表
        self.documents = all_docs
        
        if metadata:
            self.metadata.extend(metadata)
        else:
            self.metadata.extend([{} for _ in documents])
    
    def search(self, query: str, top_k: int = 3) -> List[Tuple[str, float, dict]]:
        """搜索最相似的文档"""
        if not self.embeddings or not self.documents:
            return []
        
        # 转换查询
        query_vector = self.vectorizer.transform([query])[0]
        
        # 计算余弦相似度
        similarities = []
        for doc_vector in self.embeddings:
            similarity = self._cosine_similarity(query_vector, doc_vector)
            similarities.append(similarity)
        
        # 获取top_k
        indexed_sims = list(enumerate(similarities))
        indexed_sims.sort(key=lambda x: x[1], reverse=True)
        
        results = []
        for idx, score in indexed_sims[:top_k]:
            results.append((
                self.documents[idx],
                score,
                self.metadata[idx] if idx < len(self.metadata) else {}
            ))
        
        return results
    
    def get_best_match(self, query: str) -> Optional[Tuple[str, float, dict]]:
        """获取最佳匹配"""
        results = self.search(query, top_k=1)
        return results[0] if results else None
    
    def clear(self):
        """清空索引"""
        self.documents = []
        self.embeddings = []
        self.metadata = []
        self.vectorizer = SimpleVectorizer()
    
    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        """计算余弦相似度"""
        dot_product = sum(x * y for x, y in zip(a, b))
        return dot_product  # 向量已经归一化


class TaskTypeVectorRouter:
    """基于向量搜索的任务类型路由器"""
    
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
            "分析一下数据文件",
            "帮我处理这个csv",
            "统计交易数据",
            "生成数据报表",
            "计算金额总和",
            "处理支付宝流水",
            "分析资金流向",
            "统计收支情况",
            "生成分析报告",
            "转换数据格式",
            "处理excel表格",
            "分析json数据",
            "数据可视化图表",
            "查看数据内容",
            "统计交易记录",
        ],
        'agent': [
            "综合分析多个文件",
            "深度挖掘数据规律",
            "多步骤分析并总结",
            "完整分析报告生成",
            "详细分析并生成报告",
            "根据数据生成完整报告",
            "分析并可视化展示",
            "深度分析数据特征",
            "全面分析数据内容",
            "系统性分析数据",
        ],
        'skill': [
            "使用文件操作skill",
            "执行数据分析skill",
            "调用代码执行skill",
            "用skill处理数据",
            "使用skill分析",
            "执行skill任务",
            "调用skill功能",
            "运行skill脚本",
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
        
        Returns:
            (task_type, confidence, reasoning)
        """
        # 搜索最相似的示例
        results = self.vector_search.search(query, top_k=3)
        
        if not results:
            return 'agent', 0.5, '没有匹配到任何示例，默认使用agent模式'
        
        # 统计各类型的相似度得分
        type_scores: Dict[str, List[float]] = {}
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
    """基于向量搜索的文件路径匹配器"""
    
    def __init__(self):
        """初始化文件路径匹配器"""
        self.vectorizer = SimpleVectorizer()
        self.file_paths: List[str] = []
        self.file_names: List[str] = []
        self.embeddings: List[List[float]] = []
    
    def scan_directory(self, root_path: str, exclude_patterns: Optional[List[str]] = None):
        """扫描目录并建立索引"""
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
            self.vectorizer = SimpleVectorizer()
            self.embeddings = self.vectorizer.fit_transform(self.file_names)
        
        print(f"📁 扫描完成: 找到 {len(self.file_paths)} 个文件")
    
    def find_file(
        self, 
        description: str, 
        threshold: float = 0.8, 
        top_k: int = 3
    ) -> Tuple[Optional[str], List[Tuple[str, float]]]:
        """根据描述查找文件"""
        if not self.embeddings or not self.file_paths:
            return None, []
        
        # 编码查询
        query_vector = self.vectorizer.transform([description])[0]
        
        # 计算相似度
        similarities = []
        for doc_vector in self.embeddings:
            similarity = self._cosine_similarity(query_vector, doc_vector)
            similarities.append(similarity)
        
        # 获取top_k
        indexed_sims = list(enumerate(similarities))
        indexed_sims.sort(key=lambda x: x[1], reverse=True)
        
        results = []
        for idx, score in indexed_sims[:top_k]:
            results.append((self.file_paths[idx], score))
        
        # 检查是否有超过阈值的
        if results and results[0][1] >= threshold:
            return results[0][0], results
        else:
            return None, results
    
    def refresh(self, root_path: str, exclude_patterns: Optional[List[str]] = None):
        """刷新文件索引"""
        self.file_paths = []
        self.file_names = []
        self.embeddings = []
        self.scan_directory(root_path, exclude_patterns)
    
    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        """计算余弦相似度"""
        dot_product = sum(x * y for x, y in zip(a, b))
        return dot_product  # 向量已经归一化

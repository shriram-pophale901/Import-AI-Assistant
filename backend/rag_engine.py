"""
RAG Engine for  Import AI.
Provides hybrid semantic and keyword retrieval over official Indian customs, DGFT, and BIS datasets,
with minimum similarity thresholds to prevent forced/hallucinated classifications.
"""

import json
import math
import os
import re
from typing import List, Dict, Any, Tuple


class RegulatoryKnowledgeBase:
    """In-memory persistent hybrid vector and semantic retrieval engine."""

    MIN_RELEVANCE_THRESHOLD = 0.18

    def __init__(self, data_dir: str = None):
        if data_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            data_dir = os.path.join(base_dir, "data")

        self.data_dir = data_dir
        self.records: List[Dict[str, Any]] = []
        self.hsn_index: Dict[str, Dict[str, Any]] = {}
        self.vocabulary: Dict[str, int] = {}
        self.idf: Dict[str, float] = {}
        self.doc_vectors: List[Dict[int, float]] = []
        self.load_and_index_data()

    def tokenize(self, text: str) -> List[str]:
        if not text:
            return []
        text = text.lower()
        tokens = re.findall(r'[a-z0-9]+', text)
        stop_words = {
            'the', 'and', 'for', 'with', 'that', 'this', 'from', 'under',
            'are', 'was', 'were', 'which', 'shall', 'other', 'including',
            'china', 'india', 'vietnam', 'taiwan', 'item', 'product', 'device'
        }
        return [t for t in tokens if t not in stop_words and len(t) > 1]

    def load_and_index_data(self):
        """Loads regulatory JSON documents and builds semantic TF-IDF index."""
        db_path = os.path.join(self.data_dir, "regulatory_database.json")
        if not os.path.exists(db_path):
            raise FileNotFoundError(f"Regulatory database not found at {db_path}")

        with open(db_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.records = data.get("tariff_records", [])
        self.hsn_index = {}
        corpus_tokens: List[List[str]] = []

        for rec in self.records:
            clean_code = re.sub(r'[^0-9]', '', rec.get("hsn_code", ""))
            self.hsn_index[clean_code] = rec
            self.hsn_index[rec.get("hsn_code", "")] = rec
            self.hsn_index[rec.get("formatted_hsn", "")] = rec

            search_blob = " ".join([
                rec.get("formatted_hsn", ""),
                rec.get("description", ""),
                " ".join(rec.get("keywords", [])),
                rec.get("dgft_policy", {}).get("policy_conditions", ""),
                rec.get("gri_classification_rationale", {}).get("explanation", ""),
                " ".join(rec.get("pre_import_document_checklist", []))
            ])
            tokens = self.tokenize(search_blob)
            corpus_tokens.append(tokens)

        doc_count = len(corpus_tokens)
        df_counts: Dict[str, int] = {}
        for tokens in corpus_tokens:
            for t in set(tokens):
                df_counts[t] = df_counts.get(t, 0) + 1

        self.vocabulary = {term: idx for idx, term in enumerate(sorted(df_counts.keys()))}
        self.idf = {
            term: math.log((doc_count + 1) / (df_counts[term] + 1)) + 1.0
            for term in df_counts
        }

        self.doc_vectors = []
        for tokens in corpus_tokens:
            vec: Dict[int, float] = {}
            tf: Dict[str, int] = {}
            for t in tokens:
                tf[t] = tf.get(t, 0) + 1

            sq_sum = 0.0
            for term, count in tf.items():
                if term in self.vocabulary:
                    term_idx = self.vocabulary[term]
                    weight = (1.0 + math.log(count)) * self.idf[term]
                    vec[term_idx] = weight
                    sq_sum += weight * weight

            norm = math.sqrt(sq_sum) if sq_sum > 0 else 1.0
            for t_idx in vec:
                vec[t_idx] /= norm

            self.doc_vectors.append(vec)

    def search(self, query: str, top_k: int = 3) -> List[Tuple[Dict[str, Any], float]]:
        """Hybrid semantic vector and exact keyword similarity search."""
        query_tokens = self.tokenize(query)
        if not query_tokens:
            return []

        # Check for direct HSN numeric matches in query
        numbers_in_query = re.findall(r'\b85[0-9]{2,6}\b', query.replace('.', ''))
        direct_matches = []
        for num in numbers_in_query:
            for clean_code, rec in self.hsn_index.items():
                if clean_code.startswith(num) and rec not in [m[0] for m in direct_matches]:
                    direct_matches.append((rec, 1.0))

        q_tf: Dict[str, int] = {}
        for t in query_tokens:
            q_tf[t] = q_tf.get(t, 0) + 1

        q_vec: Dict[int, float] = {}
        sq_sum = 0.0
        for term, count in q_tf.items():
            if term in self.vocabulary:
                term_idx = self.vocabulary[term]
                weight = (1.0 + math.log(count)) * self.idf[term]
                q_vec[term_idx] = weight
                sq_sum += weight * weight

        q_norm = math.sqrt(sq_sum) if sq_sum > 0 else 1.0
        for t_idx in q_vec:
            q_vec[t_idx] /= q_norm

        scores: List[Tuple[int, float]] = []
        for doc_idx, doc_vec in enumerate(self.doc_vectors):
            dot = sum(doc_vec.get(t_idx, 0.0) * w for t_idx, w in q_vec.items())

            # Keyword boost only when exact query tokens match curated domain keywords
            rec = self.records[doc_idx]
            rec_keywords = [k.lower() for k in rec.get("keywords", [])]
            kw_boost = 0.0
            for q_tok in set(query_tokens):
                for kw in rec_keywords:
                    kw_words = kw.split()
                    if q_tok == kw or q_tok in kw_words:
                        kw_boost += 0.12
                        break

            final_score = min(dot + min(kw_boost, 0.45), 0.99)
            scores.append((doc_idx, final_score))

        scores.sort(key=lambda x: x[1], reverse=True)

        results: List[Tuple[Dict[str, Any], float]] = []
        seen_codes = set()

        for rec, score in direct_matches:
            code = rec["hsn_code"]
            if code not in seen_codes:
                results.append((rec, score))
                seen_codes.add(code)

        for doc_idx, score in scores:
            rec = self.records[doc_idx]
            code = rec["hsn_code"]
            if code not in seen_codes:
                results.append((rec, round(score, 4)))
                seen_codes.add(code)
            if len(results) >= top_k:
                break

        return results

    def is_relevant_match(self, matches: List[Tuple[Dict[str, Any], float]]) -> bool:
        """Determines if the top retrieved match meets the minimum relevance threshold."""
        if not matches:
            return False
        _, top_score = matches[0]
        return top_score >= self.MIN_RELEVANCE_THRESHOLD

    def get_by_hsn(self, hsn_code: str) -> Dict[str, Any]:
        """Direct lookup by 8-digit or formatted HSN."""
        clean = re.sub(r'[^0-9]', '', hsn_code)
        return self.hsn_index.get(clean) or self.hsn_index.get(hsn_code)


# Singleton instance
rag_engine = RegulatoryKnowledgeBase()

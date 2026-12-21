"""NER density detector: scores text by entity density (spaCy + tech terms)."""

from __future__ import annotations


class NERDensityDetector:
    """Detect named-entity density using spaCy NER plus a supplementary tech-term list."""

    name = "ner_density"
    weight = 0.25

    def __init__(self) -> None:
        import spacy

        self.nlp = spacy.load("en_core_web_sm")

    def score(self, text: str) -> float:
        """Return 0.0-1.0 based on entity density relative to token count."""
        doc = self.nlp(text)
        if len(doc) == 0:
            return 0.0

        # Tech terms spaCy's default NER model misses
        tech_terms = {
            "postgres", "postgresql", "mysql", "mongodb", "redis", "sqlite", "clickhouse",
            "cockroachdb", "cassandra", "dynamodb", "mariadb", "supabase", "neon",
            "react", "vue", "angular", "svelte", "nextjs", "nuxt", "fastapi", "django",
            "flask", "express", "nestjs", "remix", "astro", "gatsby",
            "docker", "kubernetes", "nginx", "webpack", "vite", "electron", "tauri",
            "python", "typescript", "javascript", "rust", "golang", "java", "kotlin",
            "swift", "ruby", "elixir", "zig", "c++", "c#",
            "chromadb", "pinecone", "qdrant", "faiss", "langchain", "llamaindex",
            "pytorch", "tensorflow", "spacy", "huggingface", "ollama", "transformers",
            "github", "gitlab", "aws", "gcp", "azure", "cloudflare", "vercel", "netlify",
            "graphql", "grpc", "trpc", "rest", "websocket", "protobuf",
            "kafka", "rabbitmq", "celery", "airflow", "prefect",
            "linux", "ubuntu", "debian", "centos", "macos", "windows",
            "npm", "yarn", "pnpm", "pip", "cargo", "brew",
        }

        spacy_ent_count = len(doc.ents)
        tech_matches = sum(1 for token in doc if token.text.lower() in tech_terms)
        total_entities = spacy_ent_count + tech_matches
        density = total_entities / len(doc)
        # Normalize: 0.20 entity-per-token density maps to 1.0
        return min(1.0, density / 0.20)

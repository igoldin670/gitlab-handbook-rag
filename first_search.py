import sys

from sentence_transformers import SentenceTransformer

from chunking import PAGE, split_page

question = sys.argv[1]

chunks = [(title, body) for title, body in split_page(PAGE.read_text()) if body]
texts = [title + "\n" + body for title, body in chunks]

model = SentenceTransformer("BAAI/bge-small-en-v1.5", device="cpu")
chunk_vectors = model.encode(texts, normalize_embeddings=True)
question_vector = model.encode(question, normalize_embeddings=True)

scores = chunk_vectors @ question_vector

for i in scores.argsort()[::-1][:5]:
    print(round(float(scores[i]), 3), chunks[i][0])

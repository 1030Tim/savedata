import torch
import torch.nn as nn
from torch.nn import functional as F

class Head(nn.Module):
    """ 單頭自注意力機制 (Single-Head Self-Attention) """
    # n_embd：輸入 token embedding 的維度
    # head_size：此 Attention Head 中 Query、Key、Value 的輸出維度
    def __init__(self, head_size, n_embd, block_size): # 建構子
        super().__init__() # 初始pytorch模組
        self.key = nn.Linear(n_embd, head_size, bias=False) # token 如何可以被比對，linear線性轉換
        self.query = nn.Linear(n_embd, head_size, bias=False) # token 想找的資訊
        self.value = nn.Linear(n_embd, head_size, bias=False) # token 可以提供什麼資訊
        self.register_buffer('tril', torch.tril(torch.ones(block_size, block_size))) # 回傳三角形1矩陣
        #10000
        #11000
        #11100
        #11110 避免看到後面的token
        self.head_size = head_size # 模型維度


    def forward(self, x):
        #B	Batch size，一次處理多少筆序列
        #T	Time steps，序列中的 token 數量
        #C	每個 token 的向量維度
        B, T, C = x.shape # x.shape == (2, 4, 200) 2比序列一次有4個token 一個token 200 維

        k = self.key(x) # 上面建構子線性轉換，配對
        q = self.query(x) # 上面建構子線性轉換，配對
        wei = q @ k.transpose(-2, -1) * (self.head_size ** -0.5)# 算分數 
        wei = wei.masked_fill(self.tril[:T, :T] == 0, float('-inf'))
        wei = F.softmax(wei, dim=-1)
        v = self.value(x)
        out = wei @ v
        return out

class MultiHeadAttention(nn.Module):
    """ 多頭自注意力機制 (Multi-Head Attention) """
    def __init__(self, num_heads, head_size, n_embd, block_size):
        super().__init__()
        self.heads = nn.ModuleList([Head(head_size, n_embd, block_size) for _ in range(num_heads)])
        self.proj = nn.Linear(n_embd, n_embd)

    def forward(self, x):
        out = torch.cat([h(x) for h in self.heads], dim=-1)
        return self.proj(out)

class FeedForward(nn.Module):
    """ 前饋神經網路 """
    def __init__(self, n_embd):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(n_embd, 4 * n_embd),
            nn.ReLU(),
            nn.Linear(4 * n_embd, n_embd),
        )

    def forward(self, x):
        return self.net(x)

class Block(nn.Module):
    """ Transformer 區塊 (Pre-LayerNorm) """
    def __init__(self, n_embd, n_head, block_size):
        super().__init__()
        head_size = n_embd // n_head
        self.sa = MultiHeadAttention(n_head, head_size, n_embd, block_size)
        self.ffwd = FeedForward(n_embd)
        self.ln1 = nn.LayerNorm(n_embd)
        self.ln2 = nn.LayerNorm(n_embd)

    def forward(self, x):
        x = x + self.sa(self.ln1(x))
        x = x + self.ffwd(self.ln2(x))
        return x

class SmallGPT(nn.Module):
    """ 小型 GPT 語言模型主體 """
    def __init__(self, vocab_size, n_embd, block_size, n_head, n_layer):
        super().__init__()
        self.block_size = block_size
        self.token_embedding_table = nn.Embedding(vocab_size, n_embd)
        self.position_embedding_table = nn.Embedding(block_size, n_embd)
        self.blocks = nn.Sequential(*[Block(n_embd, n_head, block_size) for _ in range(n_layer)])
        self.ln_f = nn.LayerNorm(n_embd)
        self.lm_head = nn.Linear(n_embd, vocab_size)

    def forward(self, idx, targets=None):
        B, T = idx.shape
        tok_emb = self.token_embedding_table(idx)
        pos_emb = self.position_embedding_table(torch.arange(T, device=idx.device))
        x = tok_emb + pos_emb
        x = self.blocks(x)
        x = self.ln_f(x)
        logits = self.lm_head(x)

        if targets is None:
            loss = None
        else:
            B, T, C = logits.shape
            logits = logits.view(B * T, C)
            targets = targets.view(B * T)
            loss = F.cross_entropy(logits, targets)

        return logits, loss

    def generate(self, idx, max_new_tokens):
        for _ in range(max_new_tokens):
            idx_cond = idx[:, -self.block_size:]
            logits, _ = self(idx_cond)
            logits = logits[:, -1, :] # 僅取最後一個時間步
            
            # 改用 argmax（貪婪搜尋），穩定輸出、避免無限迴圈
            idx_next = torch.argmax(logits, dim=-1, keepdim=True)
            
            idx = torch.cat((idx, idx_next), dim=1)
        return idx


# --- 中文互動測試 ---
if __name__ == "__main__":
    # 1. 準備訓練文本
    text = "機器學習與深度學習是人工智慧的重要核心。Transformer 模型改變了自然語言處理的世界。"
    
    # 建立字元級別的詞彙表
    chars = sorted(list(set(text)))
    vocab_size = len(chars)
    
    stoi = {ch: i for i, ch in enumerate(chars)}
    itos = {i: ch for i, ch in enumerate(chars)}
    
    encode = lambda s: [stoi[c] for c in s]
    decode = lambda l: ''.join([itos[i] for i in l])

    print(f"詞彙表大小 (Vocab Size): {vocab_size}")

    # 2. Hyperparameters
    block_size = 16   # Context length
    n_embd = 64       # Embedding dimension
    n_head = 4        # Attention heads
    n_layer = 2       # Transformer blocks

    model = SmallGPT(vocab_size, n_embd, block_size, n_head, n_layer)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)

    # 3. 簡單過擬合訓練
    data = torch.tensor(encode(text), dtype=torch.long)
    x = data[:block_size].unsqueeze(0)
    y = data[1:block_size+1].unsqueeze(0)

    print("開始進行簡單訓練...")
    for step in range(1000000):
        optimizer.zero_grad()
        logits, loss = model(x, y)
        loss.backward()
        optimizer.step()
    print(f"訓練完成，最終 Loss: {loss.item():.4f}")

    # 4. 輸入中文測試回覆
    prompt = "機器"
    print(f"\n輸入提示詞: {prompt}")
    
    context = torch.tensor([encode(prompt)], dtype=torch.long)
    generated_ids = model.generate(context, max_new_tokens=20)[0].tolist()
    
    output_text = decode(generated_ids)
    print(f"模型回覆: {output_text}")

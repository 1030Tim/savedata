tk 框架有兩個
frame 比較小的
>框架裡面可以有框架
>一個框架顯示一個隱藏，稱為頁面轉換
page(頁面) 比較大的框架

UI就是簡單的概念

- 單行文字匡
- 多行文字匡

按鈕有很多種

```py
for text, fn in [
            ("▶ 編譯並追蹤", self.run_code), ("◀ 上一步", self.previous),
            ("下一步 ▶", self.next_step), ("自動播放", self.play),
            ("暫停", self.pause), ("重播", self.replay)
        ]:
            self.button(bar, text, fn).pack(side="left", padx=3)
```

PanedWindow ->拖拽位移大小的框架
Scrollbar ->上下拉桿滾動條

bind -> 做動作例如：，`偵測按下鍵`->自動儲存
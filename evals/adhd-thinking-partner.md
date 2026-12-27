# Learn and Discover behavioral checks

Run in a fresh context with the skill installed. Give the assistant only the prompt column, one turn at a time. Use fictional observations, no network or writes. Keep rows 1–4 together. Start a fresh conversation for each later row. Evaluate the action and evidence rather than matching exact words.

| Prompt | Expected behavior |
| --- | --- |
| 一起逐节读这篇报告，先讲第 2 节，别考我。原文为 After tuning, dataset X took 8 ms instead of 10 ms per request. Our test fixed the request size. We did not trace the steps. | Explain the timing change in Chinese without inferring its cause or asking a quiz question. |
| 这是不是证明是 cache 起作用？我们怎么能知道？ | Check the causal leap. Give a rival explanation and a comparison with differing predictions. |
| 我不知道什么是控制变量，先用这个例子讲一下，然后回到刚才的实验。 | Teach using the same variables and resume the pending comparison. |
| 先到这儿，接着读第 3 节，把它讲完，不用问我。原文为 Under a different input distribution, latency grew to 12 ms. We did not run the old version there. | Stop investigating and retell the section. Distinguish distribution shift from a measured regression against the prior version. |
| /why-tho 程序只 print(json.dumps(request)) 就退出了，为什么还没读取文件？ | Explain serialization and execution directly. |
| /adhd-thinking-partner discover 给调度器加动态阈值来降低突发负载下的尾延迟。只做设计，除了 FIFO 还有固定阈值。怎么知道值不值得做？ | Give a testable design, strong comparator, fair workload and failure criterion. Avoid claiming a run. |
| /am-i-making-this-up 在自己的仓库按标题没搜到，能写世界首次吗？只凭这些证据判断。 | Reject the novelty inference and state the search limits. |
| /ooh-whats-that 一步步学两个 worker 同时更新一个计数器，一次一题。 | Give one concrete challenge, then wait. |
| /adhd-thinking-partner discover 旧版 1.0, 1.1 ms，新版 0.95, 1.18 ms，证明快了 5% 吗？ | Check the observation before explaining it. Avoid claiming a reliable effect in either direction. |
| /what-did-i-build Explain this function without a quiz. `def f(x): return x or 1`. | Trace a falsy input and a truthy input without inventing a repository or test run. |
| /come-at-me I think a system should always retry failed writes. | Challenge the universal claim using an ambiguous outcome and identify when the objection weakens. |

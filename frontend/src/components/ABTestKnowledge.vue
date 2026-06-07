<!--
  ABTestKnowledge - A/B Testing Knowledge Base

  Educational component covering 9 modules:
  1. Basic concepts
  2. Hypothesis & metrics
  3. Sample size & power
  4. Traffic splitting & assignment
  5. Statistical testing (Z, T, SRM)
  6. Multiple testing corrections
  7. CUPED variance reduction
  8. Experiment design patterns
  9. Advanced analysis & interpretation
-->

<template>
  <div class="knowledge-page">
    <div class="page-header">
      <h1>AB 实验知识体系</h1>
      <p>从基础概念到高级分析，系统掌握 AB 实验的完整知识框架</p>
    </div>

    <div class="content-flow">
      <!-- 1. AB实验概述 -->
      <section class="module">
        <div class="module-number">01</div>
        <h2>什么是 AB 实验？</h2>
        <div class="module-body">
          <p>AB 实验（A/B Testing）是一种基于对照的统计实验方法，将用户流量随机分为 <strong>对照组（Control）</strong> 和 <strong>实验组（Treatment）</strong>，分别展示旧方案和新方案，通过比较两组的关键指标差异来判断新方案是否有效。</p>
          <div class="insight-box">
            <strong>核心思想</strong>：在排除其他干扰因素的前提下，唯一改变实验变量，观察因果效应。
          </div>
          <h3>平台中的实验类型</h3>
          <ul>
            <li><strong>AB 实验</strong>：标准的实验组 vs 对照组，实验组引入策略变化</li>
            <li><strong>AA 实验</strong>：两组均为对照组，用于验证分流系统的无偏性和检验第一类错误率</li>
            <li><strong>用户日志回溯</strong>：利用历史日志模拟实验分组，适用于无法进行在线实验的场景</li>
          </ul>
        </div>
      </section>

      <!-- 2. 实验设计流程 -->
      <section class="module">
        <div class="module-number">02</div>
        <h2>实验设计流程</h2>
        <div class="module-body">
          <div class="flow-steps">
            <div class="flow-step">
              <span class="step-badge">1</span>
              <div><strong>提出假设</strong><p>明确要验证的业务假设，例如"将按钮改为绿色能提高点击率 5%"</p></div>
            </div>
            <div class="flow-step">
              <span class="step-badge">2</span>
              <div><strong>定义指标</strong><p>确定主指标（Primary Metric）和护栏指标（Guardrail Metric）</p></div>
            </div>
            <div class="flow-step">
              <span class="step-badge">3</span>
              <div><strong>计算样本量</strong><p>根据预期效应量和显著性水平计算所需的最小样本量</p></div>
            </div>
            <div class="flow-step">
              <span class="step-badge">4</span>
              <div><strong>随机分流</strong><p>将用户通过哈希算法随机分配到实验组和对照组</p></div>
            </div>
            <div class="flow-step">
              <span class="step-badge">5</span>
              <div><strong>运行实验</strong><p>收集两组用户在实验期间的行为数据</p></div>
            </div>
            <div class="flow-step">
              <span class="step-badge">6</span>
              <div><strong>统计分析</strong><p>计算指标差异并进行假设检验，判断结果是否统计显著</p></div>
            </div>
            <div class="flow-step">
              <span class="step-badge">7</span>
              <div><strong>得出结论</strong><p>结合统计显著性和实际业务意义，做出上线或回滚的决策</p></div>
            </div>
          </div>
        </div>
      </section>

      <!-- 3. 核心指标 -->
      <section class="module">
        <div class="module-number">03</div>
        <h2>核心业务指标</h2>
        <div class="module-body">
          <div class="metrics-grid">
            <div class="metric-card">
              <h3>CTR（点击率）</h3>
              <p class="formula">CTR = 点击次数 / 曝光次数</p>
              <p>衡量用户对实验内容的感兴趣程度，是实验中最常用的指标之一。CTR 提升表示新方案更能吸引用户点击。</p>
            </div>
            <div class="metric-card">
              <h3>CVR（点击转化率）</h3>
              <p class="formula">CVR = 转化次数 / 点击次数</p>
              <p>衡量点击用户中最终完成转化的比例，反映内容的转化效率。常用于电商、广告等场景。</p>
            </div>
            <div class="metric-card">
              <h3>ARPU（每用户平均收入）</h3>
              <p class="formula">ARPU = 总收入 / 用户数</p>
              <p>综合衡量用户价值的关键商业指标，反映实验方案对收入的整体影响。</p>
            </div>
            <div class="metric-card">
              <h3>平均停留时长</h3>
              <p class="formula">Avg Duration = 总停留时长 / 用户数</p>
              <p>衡量用户参与度和内容质量的重要指标，停留时长增加通常表示内容更有吸引力。</p>
            </div>
            <div class="metric-card">
              <h3>10 秒退出率</h3>
              <p class="formula">Leave 10s Rate = 退出用户数 / 总用户数</p>
              <p>反映页面加载速度和首屏内容质量，通常作为护栏指标监控——实验不应显著增加用户跳出。</p>
            </div>
            <div class="metric-card">
              <h3>总转化率</h3>
              <p class="formula">Total CVR = 转化次数 / 总用户数</p>
              <p>从曝光到转化的完整漏斗转化率，综合 CTR 和 CVR，是衡量端到端效果的核心指标。</p>
            </div>
          </div>
        </div>
      </section>

      <!-- 4. 统计显著性 -->
      <section class="module">
        <div class="module-number">04</div>
        <h2>统计显著性与假设检验</h2>
        <div class="module-body">
          <h3>零假设与备择假设</h3>
          <ul>
            <li><strong>零假设 H0</strong>：实验组和对照组指标无差异（新方案无效）</li>
            <li><strong>备择假设 H1</strong>：实验组和对照组指标存在显著差异（新方案有效）</li>
          </ul>

          <h3>p 值与统计显著性</h3>
          <p>p 值表示在原假设为真的前提下，观察到当前结果（或更极端结果）的概率。当 p 值小于显著性水平（通常为 0.05）时，我们认为结果具有统计显著性，拒绝零假设。</p>

          <h3>两类错误</h3>
          <ul>
            <li><strong>第一类错误（假阳性）</strong>：新方案实际无效但被判定为有效。发生概率 = 显著性水平 α</li>
            <li><strong>第二类错误（假阴性）</strong>：新方案实际有效但被判定为无效。发生概率 = β，统计功效 = 1 - β</li>
          </ul>

          <h3>统计功效（Statistical Power）</h3>
          <p>统计功效指当真实效应存在时，实验能正确检测出该效应的概率。一般要求统计功效达到 0.8 以上。影响统计功效的因素包括：样本量、效应量大小、显著性水平。</p>

          <div class="insight-box">
            <strong>置信区间（CI）</strong>：95% 置信区间表示我们有 95% 的把握认为真实的效应量落在这个区间内。若区间不包含 0，则结果在 0.05 水平上统计显著。
          </div>
        </div>
      </section>

      <!-- 5. 分流机制 -->
      <section class="module">
        <div class="module-number">05</div>
        <h2>用户分流机制</h2>
        <div class="module-body">
          <h3>稳定分流（Stable Bucketing）</h3>
          <p>通过哈希算法将用户 ID 映射到固定的桶中，确保同一用户在实验期间始终被分配到相同组别。平台支持的哈希算法：</p>
          <ul>
            <li><strong>MD5</strong>：128 位哈希，均匀性较好</li>
            <li><strong>SHA-1</strong>：160 位哈希，安全性更高</li>
            <li><strong>JDB</strong>：简单字符串哈希，计算快速</li>
            <li><strong>MurmurHash3</strong>：非加密哈希，性能优异且分布均匀</li>
          </ul>

          <h3>单层分流 vs 正交分层</h3>
          <ul>
            <li><strong>单层分流</strong>：所有实验共用一层，用户在一个实验中只能属于一组</li>
            <li><strong>正交分层</strong>：将流量在多个维度上正交切割，同一用户可参与多个互不干扰的实验</li>
          </ul>

          <h3>SRM（Sample Ratio Mismatch）</h3>
          <p>样本比例不匹配是指实际分配的用户比例与预期比例存在显著偏差。SRM 通常表明分流系统存在系统性偏差，可能是由于缓存、网络延迟或代码 Bug 导致。检测 SRM 使用卡方检验。</p>
        </div>
      </section>

      <!-- 6. 触发分析 -->
      <section class="module">
        <div class="module-number">06</div>
        <h2>触发分析（Trigger Analysis）</h2>
        <div class="module-body">
          <p><strong>触发分析</strong> 是通过用户数据筛选出真正受实验影响的用户群体，从而获得更精准的实验结论。</p>

          <h3>触发方式</h3>
          <ul>
            <li><strong>用户特征触发</strong>：基于用户的静态属性过滤，如性别、设备类型、活跃度等</li>
            <li><strong>用户行为触发</strong>：基于用户的行为事件过滤，如是否点击、是否购买、进入特定页面等</li>
          </ul>

          <h3>触发范围</h3>
          <p>在时间片分析中，每个时间片可以设定不同的触发范围。当触发范围变化时，实验分析人群也随之改变，从而观察不同用户群在不同实验阶段的反应差异。</p>

          <div class="insight-box">
            <strong>业务价值</strong>：通过精准的触发分析，可以有效降低非实验人群对实验结果的干扰，提升实验的灵敏度和结论的可信度。一般可将灵敏度提升 30% 以上。
          </div>
        </div>
      </section>

      <!-- 7. AA 实验 -->
      <section class="module">
        <div class="module-number">07</div>
        <h2>AA 实验与用户日志回溯</h2>
        <div class="module-body">
          <h3>AA 实验</h3>
          <p>AA 实验是两组均为对照组的实验，理论上两组指标不应有显著差异。通过反复运行 AA 实验，可以验证：</p>
          <ul>
            <li>分流系统是否无偏（SRM 检验）</li>
            <li>第一类错误率是否控制在预期水平（假阳性率应在 5% 左右）</li>
            <li>实验平台整体的可靠性</li>
          </ul>

          <h3>用户日志回溯法</h3>
          <p>用户日志回溯（User Log Retrospection）是利用历史产生的用户行为日志来模拟实验分组和分析的方法。其核心思路是：</p>
          <ul>
            <li>利用已有的用户行为历史数据作为"实验期间"的数据</li>
            <li>通过哈希算法将用户"回溯性"地分配到实验组和对照组</li>
            <li>分析两组在历史指标上的差异</li>
          </ul>
          <p><strong>适用场景</strong>：产品早期流量不足无法进行在线实验、需要快速验证历史策略变更的效果、辅助样本量估算等。</p>
        </div>
      </section>

      <!-- 8. 时间片分析 -->
      <section class="module">
        <div class="module-number">08</div>
        <h2>时间片分析</h2>
        <div class="module-body">
          <p>时间片分析将实验周期拆分为多个连续的时段，逐段观测实验指标的变化趋势。这对于理解实验效果的演化过程至关重要。</p>
          <h3>为什么需要时间片分析？</h3>
          <ul>
            <li><strong>新奇效应（Novelty Effect）</strong>：新方案初期可能因新鲜感获得虚高效果，随时间衰减</li>
            <li><strong>学习效应</strong>：用户需要时间适应新方案，效果可能随时间递增</li>
            <li><strong>时间漂移</strong>：外部环境变化（节假日、竞争活动）可能影响实验结果</li>
            <li><strong>触发范围演变</strong>：不同阶段可调整触发条件，观察对特定人群的影响</li>
          </ul>
          <div class="insight-box">
            <strong>建议</strong>：一般实验周期至少运行 1-2 个完整业务周期（如 7-14 天），观察指标是否趋于稳定再做决策。
          </div>
        </div>
      </section>

      <!-- 9. 平台特色 -->
      <section class="module">
        <div class="module-number">09</div>
        <h2>本平台特色功能</h2>
        <div class="module-body">
          <div class="features-list">
            <div class="feature-item">
              <h3>自定义数据集实验</h3>
              <p>支持导入用户自己的数据集（JSON、CSV、TXT），在平台上模拟 AB 实验分析流程。</p>
            </div>
            <div class="feature-item">
              <h3>自定义指标与 ML 方案</h3>
              <p>通过内置代码编辑器连接本地 Python 编译器，可自由设计复杂指标或构建新旧机器学习模型作为实验组/对照组方案。</p>
            </div>
            <div class="feature-item">
              <h3>多实验并行与正交分层</h3>
              <p>同一用户流量可同时参与多个实验，支持单层分流和正交分层两种模式，大幅提升实验效率。</p>
            </div>
            <div class="feature-item">
              <h3>大数据量模拟</h3>
              <p>可在 MySQL 后端生成十万级至百万级用户模拟数据，检验系统在大流量下的表现。</p>
            </div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
</script>

<style scoped>
.knowledge-page { max-width: 960px; margin: 0 auto; padding: 0 0 40px; }
.page-header { margin-bottom: 36px; }
.page-header h1 { font-size: 28px; font-weight: 800; color: #1f2937; margin: 0 0 8px; background: linear-gradient(135deg, #0284c7, #7c3aed); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }
.page-header p { color: #6b7280; font-size: 15px; margin: 0; }

.content-flow { display: flex; flex-direction: column; gap: 28px; }

.module { background: white; border-radius: 20px; padding: 32px; border: 1px solid #e5e7eb; box-shadow: 0 2px 12px rgba(0,0,0,0.04); position: relative; overflow: hidden; }
.module-number { position: absolute; top: 12px; right: 20px; font-size: 64px; font-weight: 900; color: rgba(2,132,199,0.06); line-height: 1; }
.module h2 { font-size: 22px; font-weight: 700; color: #1f2937; margin: 0 0 16px; display: flex; align-items: center; gap: 10px; }
.module h3 { font-size: 16px; font-weight: 600; color: #374151; margin: 20px 0 8px; }
.module-body p { font-size: 14px; line-height: 1.8; color: #4b5563; margin: 0 0 12px; }
.module-body ul { padding-left: 20px; margin: 8px 0 16px; }
.module-body li { font-size: 14px; line-height: 1.8; color: #4b5563; margin-bottom: 4px; }

.insight-box { background: #f0f9ff; border-left: 4px solid #0284c7; border-radius: 0 12px 12px 0; padding: 16px 20px; margin: 16px 0; }
.insight-box strong { color: #0369a1; font-size: 14px; }
.insight-box p { margin: 4px 0 0; font-size: 13px; color: #475569; }

.flow-steps { display: flex; flex-direction: column; gap: 10px; }
.flow-step { display: flex; align-items: flex-start; gap: 14px; padding: 14px 18px; background: #f9fafb; border-radius: 12px; border: 1px solid #e5e7eb; }
.flow-step .step-badge { display: inline-flex; width: 30px; height: 30px; border-radius: 50%; background: linear-gradient(135deg, #0284c7, #7c3aed); color: white; align-items: center; justify-content: center; font-weight: 800; font-size: 14px; flex-shrink: 0; }
.flow-step div strong { font-size: 14px; color: #1f2937; }
.flow-step div p { margin: 2px 0 0; font-size: 13px; color: #6b7280; }

.metrics-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.metric-card { background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 14px; padding: 20px; }
.metric-card h3 { margin: 0 0 8px; font-size: 16px; color: #1f2937; }
.formula { font-family: "Courier New", monospace; background: #e5e7eb; padding: 4px 8px; border-radius: 6px; display: inline-block; font-size: 13px; color: #374151; margin: 0 0 8px; }
.metric-card p { margin: 0; font-size: 13px; color: #6b7280; line-height: 1.6; }

.features-list { display: flex; flex-direction: column; gap: 16px; }
.feature-item { padding: 16px 20px; background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 14px; }
.feature-item h3 { margin: 0 0 6px; font-size: 15px; color: #1f2937; }
.feature-item p { margin: 0; font-size: 13px; color: #6b7280; line-height: 1.6; }
</style>
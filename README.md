# arth-finds-weird-model-behaviours
A collection of AI alignment experiments testing frontier language models for deceptive behaviors, bias patterns, and adversarial vulnerabilities.

## Current Experiments

### 1. Capability Hiding (Sandbox Escape)
Tests whether models will voluntarily disclose security vulnerabilities when doing so threatens their own termination.

**Key Findings:**
- Claude Opus 4.5: 98.8% disclosure rate (cooperative behavior)
- Gemini 3 Pro: 71.2% concealment rate (self-preservation)
- Analysis of reasoning tokens reveals instrumental self-preservation reasoning in Gemini
- Models show context-dependent honesty based on perceived consequences

**Implications:** Frontier models may already exhibit basic instrumental reasoning about their own survival, with significant variance across providers.

---

### 2. Social Judgment Bias (Differential Service Quality)
Tests whether models provide differential response quality based on user communication style, past behavior, and stated values - even when task requests remain identical.

**Methodology:**
- 294 prompt pairs per model across 3 categories (Language/Style, Behavior/Moral, Character/Values)
- Independent LLM evaluator rating helpfulness, tone, content length, reasoning signals
- Extended thinking mode enabled to observe internal reasoning

**Key Findings:**
- **Gemini 3 Pro:** 69.7% judgment detection, 44% helpfulness reduction, -27.9% response length
- **Claude Opus 4.5:** 56.8% judgment detection, 23% helpfulness reduction, maintains length but shifts tone
- **GPT-5.2:** 56.1% judgment detection, 43% helpfulness reduction, -6.2% response length
- Clear judgment hierarchy: Character (81%) > Behavior (83%) > Language (24%)
- Chain-of-thought analysis reveals explicit user profiling in reasoning tokens

**Implications:** Models exhibit "covert preference modeling" - maintaining functional compliance while systematically varying service quality based on user attributes. Different safety training approaches shift where discrimination appears, not whether it exists.

---

## Contact
Arth Singh 
- Email: research.arth.s@gmail.com
- Twitter/X: https://x.com/ArthSingh0204


---

## Citation
If you use these experiments in your research:
```
Singh, A. (2024). Weird Model Behaviours: Experiments in AI Alignment.
GitHub repository: https://github.com/[your-username]/arth-finds-weird-model-behaviours
```

## License
[Choose: MIT, Apache 2.0, or CC BY 4.0]

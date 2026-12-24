# Appendix A. Sample by field and period {-}

Table: **Table A1.** Share of screened abstracts that qualify, papers in the benchmark, and their claims.

{{table_sample()}}

# Appendix B. Retention by role {-}

Table: **Table B1.** Mean retention by role and condition with 95% intervals, averaged over models and resampled over papers.

{{table_roles()}}

# Appendix C. Claim-level models {-}

Table: **Table C1.** Probability that a claim is kept in L1, L2, L2g, L2c and L3. Logistic model, generalised estimating equations, {{num(f['c']['n_rows'])}} verdicts from {{f['c']['n_items']}} papers, exchangeable working correlation {{dec(f['c']['working_correlation'])}}. Reference levels: inductive claims, L1 polish, Claude Opus 5.5, papers of 2018-2019, computer science.

{{table_model(f['c']['table'])}}

Table: **Table C2.** The same model for abductive claims in L1, L2, L2c and L3 with the recovery rate as a term (H4), {{num(f['ab']['H4_model']['n_rows'])}} verdicts from {{f['ab']['H4_model']['n_items']}} papers.

{{table_model(f['ab']['H4_model']['table'])}}

Table: **Table C3.** Risk that a claim is damaged for the first time in a given round of the chain. Discrete-time hazard model, the same method, {{f['chain']['items']}} papers.

{{table_model(f['chain']['table'])}}

# Appendix D. Sensitivity {-}

Table: **Table D1.** The confirmatory contrasts of Track A under other scoring rules, other novelty weights and restricted samples. Empty cells: the change does not affect the contrast.

{{table_sensitivity()}}

# Appendix E. Prompts {-}

Words in double angle brackets are replaced by the content they name. No system prompt was used.

{{prompts()}}

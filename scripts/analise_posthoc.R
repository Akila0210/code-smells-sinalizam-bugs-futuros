# Post hoc analyses (not part of the analysis plan in docs/analysis_plan.md, sections 1 to 4).
#   Rscript analise_posthoc.R <data_dir> <out_dir> [parts]
# parts is a subset of rs,spl,strict,count,none,grp,prior separated by commas (all by default). Runtime about 40 min.
# data_dir must contain dataset_arquivos.csv, szz/ and (optional) historico_antes_T.csv.
# Packages lme4, glmmTMB, data.table, splines (R 4.3).
suppressPackageStartupMessages({ library(data.table); library(lme4); library(glmmTMB); library(splines) })
args <- commandArgs(trailingOnly = TRUE)
DD  <- if (length(args) >= 1) args[1] else "../data"
OUT <- if (length(args) >= 2) args[2] else "../results/posthoc"
PARTS <- if (length(args) >= 3) strsplit(args[3], ",")[[1]] else c("rs", "spl", "strict", "count", "none", "grp", "prior")
dir.create(OUT, showWarnings = FALSE, recursive = TRUE)
set.seed(20271023)
logf <- file(file.path(OUT, paste0("log_posthoc_", paste(PARTS, collapse = "-"), ".txt")), open = "wt")
say <- function(...) { s <- paste0(...); cat(s, "\n"); cat(s, "\n", file = logf) }

DESIGN <- c("broken_modularization", "deep_hierarchy", "insufficient_modularization",
            "multifaceted_abstraction", "rebellious_hierarchy", "wide_hierarchy")
IMPL   <- c("complex_conditional", "complex_method", "empty_catch_block", "long_lambda_function",
            "long_identifier", "long_message_chain", "long_method", "long_parameter_list",
            "long_statement", "magic_number")
SM <- c(DESIGN, IMPL)
CTL <- glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))

d <- fread(file.path(DD, "dataset_arquivos.csv"), encoding = "UTF-8", na.strings = "")
d <- d[incluido == 1]; stopifnot(nrow(d) == 35160)
d[, pasta := gsub("/", "_", repo)]
zlog <- function(x) { y <- log1p(x); (y - mean(y)) / sd(y) }

# ================================================================== strict fix label (S8)
fx <- rbindlist(lapply(list.files(file.path(DD, "szz"), "_fix_commits.csv$", full.names = TRUE), function(f) {
  x <- fread(f, colClasses = list(character = "fix"), encoding = "UTF-8"); x[, pasta := sub("_fix_commits.csv$", "", basename(f))]; x }), fill = TRUE)
pr <- rbindlist(lapply(list.files(file.path(DD, "szz"), "_pares.csv$", full.names = TRUE), function(f) {
  x <- fread(f, colClasses = list(character = c("fix", "introdutor", "arquivo_T")), encoding = "UTF-8"); x[, pasta := sub("_pares.csv$", "", basename(f))]; x }), fill = TRUE)
s <- fx$assunto
fx[, bot    := grepl("pre-commit\\.ci|\\[bot\\]|dependabot|renovate", s, ignore.case = TRUE, perl = TRUE)]
fx[, tipo   := grepl("^\\s*(feat|refactor|docs?|chore|tests?|ci|perf|build|style)(\\([^)]*\\))?!?:", s, ignore.case = TRUE, perl = TRUE) |
               grepl("^\\s*\\[?(ENH|DOC|DOCS|MNT|MAINT|TST|BLD|PERF|STY|TYP|DEP|CI)\\]?(:|\\]|\\s)", s, perl = TRUE)]
fx[, massa  := arquivos_producao > 10]
fx[, forte  := grepl("\\b(fix(e[sd]|ing)?|bugs?|bugfix(es)?)\\b", s, ignore.case = TRUE, perl = TRUE)]
say("fixes: ", nrow(fx), "  bot: ", sum(fx$bot), "  non-fix type: ", sum(fx$tipo), "  >10 files: ", sum(fx$massa),
    "  weak terms only: ", sum(!fx$forte))
rotulo <- function(keep) {
  k <- fx[keep, .(pasta, fix)]
  p <- pr[k, on = .(pasta, fix), nomatch = 0]
  u <- unique(p[, .(pasta, arquivo = arquivo_T)]); u[, y := 1L]
  out <- u[d[, .(pasta, arquivo)], on = .(pasta, arquivo)]; out[is.na(y), y := 0L]; out$y
}
d[, y_check := rotulo(rep(TRUE, nrow(fx)))]
stopifnot(all(d$y_check == d$buggy))
keep_strict <- !fx$bot & !fx$tipo & !fx$massa
keep_strong <- keep_strict & fx$forte
d[, y_strict := rotulo(keep_strict)]
d[, y_strong := rotulo(keep_strong)]
say("fixes kept (strict): ", sum(keep_strict), "  (strict + strong terms): ", sum(keep_strong))

# ================================================================== history before T (S10)
hf <- file.path(DD, "historico_antes_T.csv")
if (file.exists(hf)) {
  h <- fread(hf, encoding = "UTF-8")
  d <- merge(d, h[, .(repo, arquivo, churn_rep, fix_antes_T, fix_forte_antes_T, autores_24m, top_autor_share)],
             by = c("repo", "arquivo"), all.x = TRUE, sort = FALSE)
  say("history rows matched: ", sum(!is.na(d$fix_antes_T)), " / ", nrow(d),
      "  churn reproduced exactly: ", round(100 * mean(d$churn_rep == d$churn_24m_antes_T, na.rm = TRUE), 2), "%")
}

b <- d[dpy_erro == "nenhum"]; b[, repo := factor(repo)]
b[, `:=`(z_loc = zlog(loc_T), z_churn = zlog(churn_24m_antes_T), l_loc = log1p(loc_T), l_churn = log1p(churn_24m_antes_T))]
stopifnot(nrow(b) == 32462)

fit <- function(f, data, terms, label) {
  m <- glmer(f, data = data, family = binomial, control = CTL)
  co <- summary(m)$coefficients
  out <- data.table(analise = label, termo = terms, OR = exp(co[terms, 1]), IC95_inf = exp(co[terms, 1] - 1.96 * co[terms, 2]),
                    IC95_sup = exp(co[terms, 1] + 1.96 * co[terms, 2]), p = co[terms, 4], singular = isSingular(m),
                    AIC = AIC(m), n = nrow(data), eventos = sum(data[[all.vars(f)[1]]]), n_proj = nlevels(droplevels(data$repo)))
  list(m = m, tab = out)
}
res <- list()

# ================================================================== RS, heterogeneity across projects
if ("rs" %in% PARTS) {
  m_ri <- glmer(buggy ~ smelly_gt10 + z_loc + z_churn + (1 | repo), data = b, family = binomial, control = CTL)
  m_rs <- glmer(buggy ~ smelly_gt10 + z_loc + z_churn + (1 + smelly_gt10 | repo), data = b, family = binomial, control = CTL)
  lrt <- anova(m_ri, m_rs)
  vc <- as.data.frame(VarCorr(m_rs)); sd_s <- vc$sdcor[vc$var1 == "smelly_gt10" & is.na(vc$var2)]
  co <- summary(m_rs)$coefficients; be <- co["smelly_gt10", 1]; se <- co["smelly_gt10", 2]
  re <- ranef(m_rs)$repo; cond <- be + re[, "smelly_gt10"]
  proj <- data.table(repo = rownames(re), log_or = cond, OR = exp(cond))
  fwrite(proj[order(OR)], file.path(OUT, "rs_or_por_projeto.csv"))
  rs <- data.table(OR = exp(be), IC95_inf = exp(be - 1.96 * se), IC95_sup = exp(be + 1.96 * se), p = co["smelly_gt10", 4],
                   sd_logOR = sd_s, PI95_inf = exp(be - 1.96 * sd_s), PI95_sup = exp(be + 1.96 * sd_s),
                   p_proj_OR_menor_1_modelo = pnorm(0, be, sd_s),
                   proj_cond_OR_menor_1 = sum(cond < 0), proj_cond_OR_maior_1 = sum(cond > 0),
                   LRT_chisq = lrt$Chisq[2], LRT_df = lrt$Df[2], LRT_p = lrt$`Pr(>Chisq)`[2], singular = isSingular(m_rs))
  fwrite(rs, file.path(OUT, "rs_resumo.csv")); say("RS: ", paste(names(rs), signif(unlist(rs), 4), collapse = "; "))
  # random slopes for the two smells that survive adjustment (one at a time, with size and churn)
  rs2 <- rbindlist(lapply(c("long_message_chain", "empty_catch_block"), function(s) {
    v <- paste0("s_", s)
    m <- glmer(as.formula(paste("buggy ~", v, "+ z_loc + z_churn + (1 +", v, "| repo)")), data = b, family = binomial, control = CTL)
    vc <- as.data.frame(VarCorr(m)); sdv <- vc$sdcor[vc$var1 == v & is.na(vc$var2)]
    co <- summary(m)$coefficients; be <- co[v, 1]; se <- co[v, 2]; cond <- be + ranef(m)$repo[, v]
    data.table(smell = s, OR = exp(be), IC95_inf = exp(be - 1.96 * se), IC95_sup = exp(be + 1.96 * se), sd_logOR = sdv,
               PI95_inf = exp(be - 1.96 * sdv), PI95_sup = exp(be + 1.96 * sdv), proj_cond_OR_menor_1 = sum(cond < 0),
               singular = isSingular(m))
  }))
  fwrite(rs2, file.path(OUT, "rs_smells.csv")); print(rs2)
  say("RS done")
}

# ================================================================== SPL, flexible size and churn (S9)
if ("spl" %in% PARTS) {
  for (k in c(10, 0, 5, 20)) {
    v <- paste0("smelly_gt", k)
    res[[paste("spl", k)]] <- fit(as.formula(paste("buggy ~", v, "+ ns(l_loc, 5) + ns(l_churn, 5) + (1|repo)")), b, v,
                                  paste0("S9 splines, cut-off >", k))$tab
    res[[paste("lin", k)]] <- fit(as.formula(paste("buggy ~", v, "+ z_loc + z_churn + (1|repo)")), b, v,
                                  paste0("log-linear, cut-off >", k))$tab
  }
  vs <- paste0("s_", SM)
  j <- fit(as.formula(paste("buggy ~", paste(vs, collapse = " + "), "+ ns(l_loc, 5) + ns(l_churn, 5) + (1|repo)")), b, vs, "S9 joint splines")$tab
  j[, p_holm := p.adjust(p, "holm")]; fwrite(j, file.path(OUT, "s9_rq2_conjunto_splines.csv"))
  say("SPL done")
}

# ================================================================== STRICT label (S8)
if ("strict" %in% PARTS) {
  for (y in c("y_strict", "y_strong")) {
    res[[paste(y, "rq3")]] <- fit(as.formula(paste(y, "~ smelly_gt10 + z_loc + z_churn + (1|repo)")), b,
                                  c("smelly_gt10", "z_loc", "z_churn"), paste("S8", y, "RQ3 main"))$tab
    res[[paste(y, "rq3_0")]] <- fit(as.formula(paste(y, "~ smelly_gt10 + (1|repo)")), b, "smelly_gt10", paste("S8", y, "RQ3 no covariates"))$tab
    vs <- paste0("s_", SM)
    j <- fit(as.formula(paste(y, "~", paste(vs, collapse = " + "), "+ z_loc + z_churn + (1|repo)")), b, vs, paste("S8", y, "joint"))$tab
    j[, p_holm := p.adjust(p, "holm")]; fwrite(j, file.path(OUT, paste0("s8_rq2_conjunto_", y, ".csv")))
  }
  desc <- b[, .(n = .N, buggy = sum(buggy), y_strict = sum(y_strict), y_strong = sum(y_strong),
                pct_buggy_smelly = 100 * mean(buggy[smelly_gt10 == 1]), pct_buggy_clean = 100 * mean(buggy[smelly_gt10 == 0]),
                pct_strict_smelly = 100 * mean(y_strict[smelly_gt10 == 1]), pct_strict_clean = 100 * mean(y_strict[smelly_gt10 == 0]))]
  fwrite(desc, file.path(OUT, "s8_descritiva.csv")); print(desc)
  say("STRICT done")
}

# ================================================================== COUNT models for RQ1 (bug introducing commits)
if ("count" %in% PARTS) {
  b[, l_loc_raw := log(loc_T)]
  cm <- function(f, lab, term) {
    m <- glmmTMB(f, data = b, family = nbinom2)
    co <- summary(m)$coefficients$cond
    data.table(analise = lab, termo = term, RR = exp(co[term, 1]), IC95_inf = exp(co[term, 1] - 1.96 * co[term, 2]),
               IC95_sup = exp(co[term, 1] + 1.96 * co[term, 2]), p = co[term, 4], est = co[term, 1], pdHess = m$sdr$pdHess, AIC = AIC(m))
  }
  cnt <- rbind(
    cm(n_introdutores ~ smelly_gt10 + (1|repo), "NB: no size term", "smelly_gt10"),
    cm(n_introdutores ~ smelly_gt10 + offset(l_loc_raw) + (1|repo), "NB: offset log(LOC) = density", "smelly_gt10"),
    cm(n_introdutores ~ l_loc_raw + (1|repo), "NB: elasticity of introducers to LOC", "l_loc_raw"),
    cm(n_introdutores ~ smelly_gt10 + ns(l_loc, 5) + (1|repo), "NB: spline size", "smelly_gt10"),
    cm(n_introdutores ~ smelly_gt10 + ns(l_loc, 5) + ns(l_churn, 5) + (1|repo), "NB: spline size + churn", "smelly_gt10"))
  fwrite(cnt, file.path(OUT, "rq1_contagem.csv")); print(cnt)
  say("COUNT done")
}

# ================================================================== NoneType files kept with implementation smells (replaces S1)
if ("none" %in% PARTS) {
  a <- copy(d); a[, repo := factor(repo)]
  icol <- paste0("n_", IMPL)
  a[, n_impl := rowSums(.SD, na.rm = TRUE), .SDcols = c(icol, "n_missing_default")]
  a[, smelly_impl := as.integer(n_impl > 10)]
  a[, `:=`(z_loc = zlog(loc_T), z_churn = zlog(churn_24m_antes_T), err = as.integer(dpy_erro == "nonetype"))]
  res[["impl_noerr"]] <- fit(buggy ~ smelly_impl + z_loc + z_churn + (1|repo), a[dpy_erro == "nenhum"], "smelly_impl",
                             "S1' impl-only smelly, files without DPy errors")$tab
  res[["impl_all"]] <- fit(buggy ~ smelly_impl + z_loc + z_churn + (1|repo), a, "smelly_impl",
                           "S1' impl-only smelly, incl. NoneType files")$tab
  res[["impl_all_err"]] <- fit(buggy ~ smelly_impl + z_loc + z_churn + err + (1|repo), a, c("smelly_impl", "err"),
                               "S1' impl-only smelly, incl. NoneType files, error indicator")$tab
  say("NONE done")
}

# ================================================================== GRP, design vs implementation in the joint model
if ("grp" %in% PARTS) {
  vs <- paste0("s_", SM)
  m <- glmer(as.formula(paste("buggy ~", paste(vs, collapse = " + "), "+ z_loc + z_churn + (1|repo)")), data = b, family = binomial, control = CTL)
  be <- fixef(m)[vs]; V <- as.matrix(vcov(m))[vs, vs]
  cvec <- ifelse(SM %in% DESIGN, 1 / length(DESIGN), -1 / length(IMPL))
  est <- sum(cvec * be); se <- sqrt(drop(t(cvec) %*% V %*% cvec))
  md <- sum((SM %in% DESIGN) * be) / length(DESIGN); mi <- sum((SM %in% IMPL) * be) / length(IMPL)
  grp <- data.table(mean_OR_design = exp(md), mean_OR_impl = exp(mi), ratio_design_over_impl = exp(est),
                    IC95_inf = exp(est - 1.96 * se), IC95_sup = exp(est + 1.96 * se), p = 2 * pnorm(-abs(est / se)))
  fwrite(grp, file.path(OUT, "rq2_grupos_ajustado.csv")); print(grp)
  say("GRP done")
}

# ================================================================== PRIOR, prior fixes and authors before T (S10)
if ("prior" %in% PARTS && "fix_antes_T" %in% names(b)) {
  bb <- b[!is.na(fix_antes_T)]
  bb[, `:=`(z_prior = zlog(fix_antes_T), z_aut = zlog(autores_24m), prior_any = as.integer(fix_antes_T > 0))]
  say("PRIOR base: ", nrow(bb), " files; with >=1 prior fix: ", sum(bb$prior_any), " (", round(100 * mean(bb$prior_any), 1), "%)",
      "; Spearman prior vs churn: ", round(cor(bb$fix_antes_T, bb$churn_24m_antes_T, method = "spearman"), 3))
  res[["prior_main_same"]] <- fit(buggy ~ smelly_gt10 + z_loc + z_churn + (1|repo), bb, c("smelly_gt10", "z_loc", "z_churn"),
                                  "S10 base (same files, without history)")$tab
  res[["prior_main"]] <- fit(buggy ~ smelly_gt10 + z_loc + z_churn + z_prior + (1|repo), bb,
                             c("smelly_gt10", "z_loc", "z_churn", "z_prior"), "S10 + prior fixes")$tab
  res[["prior_aut"]] <- fit(buggy ~ smelly_gt10 + z_loc + z_churn + z_prior + z_aut + (1|repo), bb,
                            c("smelly_gt10", "z_loc", "z_churn", "z_prior", "z_aut"), "S10 + prior fixes + authors")$tab
  vs <- paste0("s_", SM)
  j <- fit(as.formula(paste("buggy ~", paste(vs, collapse = " + "), "+ z_loc + z_churn + z_prior + (1|repo)")), bb,
           c(vs, "z_loc", "z_churn", "z_prior"), "S10 joint + prior fixes")$tab
  j[termo %in% vs, p_holm := p.adjust(p, "holm")]; fwrite(j, file.path(OUT, "s10_rq2_conjunto_prior.csv"))
  say("PRIOR done")
}

if (length(res)) { out <- rbindlist(res, fill = TRUE); fwrite(out, file.path(OUT, paste0("modelos_", paste(PARTS, collapse = "-"), ".csv"))); print(out[, .(analise, termo, OR = round(OR, 3), IC95_inf = round(IC95_inf, 3), IC95_sup = round(IC95_sup, 3), p = signif(p, 3), singular, n, eventos)]) }
close(logf)
writeLines(capture.output(sessionInfo()), file.path(OUT, "sessionInfo_posthoc.txt"))

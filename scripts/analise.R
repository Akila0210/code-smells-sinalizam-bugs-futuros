# Statistical analysis of RQ1 to RQ3 and sensitivity analyses S1 to S7.
# Follows docs/analysis_plan.md.
#   Rscript analise.R ../data/dataset_arquivos.csv ../results
# Packages lme4, glmmTMB, geepack, car, data.table (R 4.3). Runtime about 10 min.

suppressPackageStartupMessages({
  library(data.table); library(lme4); library(glmmTMB); library(geepack); library(car)
})
args <- commandArgs(trailingOnly = TRUE)
ENTRADA <- if (length(args) >= 1) args[1] else "dataset_arquivos.csv"
SAIDA   <- if (length(args) >= 2) args[2] else "results"
dir.create(SAIDA, showWarnings = FALSE, recursive = TRUE)
set.seed(20261016)

DESIGN <- c("broken_modularization", "deep_hierarchy", "insufficient_modularization",
            "multifaceted_abstraction", "rebellious_hierarchy", "wide_hierarchy")
IMPL   <- c("complex_conditional", "complex_method", "empty_catch_block", "long_lambda_function",
            "long_identifier", "long_message_chain", "long_method", "long_parameter_list",
            "long_statement", "magic_number")
QP2_SMELLS <- c(DESIGN, IMPL)                        # 16 smells (Missing Default excluded)
RAROS <- c("deep_hierarchy", "rebellious_hierarchy", "long_lambda_function")
POUCAS_EXCL <- c("networkx/networkx", "Flexget/Flexget")

d <- fread(ENTRADA, encoding = "UTF-8", na.strings = "")
stopifnot(nrow(d) == 38727)
d <- d[incluido == 1]
stopifnot(nrow(d) == 35160)
d[, repo := factor(repo)]

zlog <- function(x) { y <- log1p(x); (y - mean(y)) / sd(y) }

# ================================================================ mixed model fit
# Fallback order is glmer (Laplace, bobyqa), then glmmTMB, then GEE (exchangeable).
ajusta <- function(formula, dados, termos) {
  dados <- droplevels(dados)
  metodo <- "glmer"; aviso <- ""
  fit <- tryCatch(withCallingHandlers(
    glmer(formula, data = dados, family = binomial,
          control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))),
    warning = function(w) { aviso <<- paste(aviso, conditionMessage(w)); invokeRestart("muffleWarning") }),
    error = function(e) NULL)
  problema <- is.null(fit) || isSingular(fit) || grepl("converge", aviso, ignore.case = TRUE)
  if (!problema) {
    co <- summary(fit)$coefficients
    est <- co[termos, "Estimate"]; se <- co[termos, "Std. Error"]; p <- co[termos, "Pr(>|z|)"]
  } else {
    metodo <- "glmmTMB"; aviso2 <- ""
    fit <- tryCatch(withCallingHandlers(glmmTMB(formula, data = dados, family = binomial),
      warning = function(w) { aviso2 <<- paste(aviso2, conditionMessage(w)); invokeRestart("muffleWarning") }),
      error = function(e) NULL)
    ok <- !is.null(fit) && isTRUE(fit$sdr$pdHess)
    if (ok) {
      co <- summary(fit)$coefficients$cond
      est <- co[termos, "Estimate"]; se <- co[termos, "Std. Error"]; p <- co[termos, "Pr(>|z|)"]
    } else {
      metodo <- "gee"
      fixo <- lme4::nobars(formula)
      dados <- dados[order(dados$repo), ]
      fit <- geeglm(fixo, data = dados, id = repo, family = binomial, corstr = "exchangeable")
      co <- summary(fit)$coefficients
      est <- co[termos, "Estimate"]; se <- co[termos, "Std.err"]; p <- co[termos, "Pr(>|W|)"]
    }
    aviso <- paste("glmer:", trimws(aviso), "| isSingular/error")
  }
  list(fit = fit, metodo = metodo, aviso = trimws(aviso),
       tab = data.table(termo = termos, OR = exp(est), IC95_inf = exp(est - 1.96 * se),
                        IC95_sup = exp(est + 1.96 * se), p = p, metodo = metodo,
                        n = nrow(dados), n_buggy = sum(dados[[all.vars(formula)[1]]]),
                        n_projetos = nlevels(dados$repo)))
}

vif_merMod <- function(fit) {
  out <- tryCatch(car::vif(fit), error = function(e) NA)
  if (is.matrix(out)) out <- out[, 1]
  out
}

# ================================================================ Cliff's delta
# delta is P(X>Y) minus P(X<Y), from the U statistic, with a 95% CI by percentile bootstrap (2,000).
cliff <- function(x, y) {
  r <- rank(c(x, y)); n1 <- length(x); n2 <- length(y)
  U <- sum(r[seq_len(n1)]) - n1 * (n1 + 1) / 2
  2 * U / (n1 * n2) - 1
}
cliff_ic <- function(x, y, B = 2000) {
  b <- replicate(B, cliff(sample(x, replace = TRUE), sample(y, replace = TRUE)))
  c(delta = cliff(x, y), quantile(b, c(.025, .975)))
}
mag_cliff <- function(v) cut(abs(v), c(-Inf, .147, .33, .474, Inf),
                             labels = c("negligible", "small", "medium", "large"))

# ================================================================ analysis bases
base13 <- function(x) x[dpy_erro == "nenhum"]          # RQ1, RQ3, RQ2 design smells
base_smell <- function(x, s) if (s %in% DESIGN) base13(x) else x  # RQ2 per smell models

# ================================================================ RQ1
qp1 <- function(x, corte = 10, rotulo = "main", y = "buggy") {
  b <- base13(x); b[, smelly := get(paste0("smelly_gt", corte))]
  b[, dens := if (y == "buggy") densidade_kloc else n_introdutores_ate_T / (loc_T / 1000)]
  xs <- b[smelly == 1, dens]; xc <- b[smelly == 0, dens]
  mw <- wilcox.test(xs, xc, exact = FALSE)
  cd <- cliff_ic(xs, xc)
  m <- ajusta(as.formula(paste(y, "~ smelly + (1|repo)")), b, "smelly")
  proj <- b[, .(med_s = median(dens[smelly == 1]), med_c = median(dens[smelly == 0]),
                mean_s = mean(dens[smelly == 1]), mean_c = mean(dens[smelly == 0]),
                ns = sum(smelly == 1), nc = sum(smelly == 0)), by = repo][ns > 0 & nc > 0]
  data.table(analise = rotulo, corte = paste0(">", corte), y = y,
             n_smelly = length(xs), n_clean = length(xc),
             pct_smelly = round(100 * length(xs) / nrow(b), 1),
             mediana_smelly = median(xs), mediana_clean = median(xc),
             media_smelly = mean(xs), media_clean = mean(xc),
             pct_buggy_smelly = 100 * mean(b[smelly == 1][[y]]),
             pct_buggy_clean = 100 * mean(b[smelly == 0][[y]]),
             mw_W = unname(mw$statistic), mw_p = mw$p.value,
             cliff = cd[1], cliff_inf = cd[2], cliff_sup = cd[3], cliff_mag = as.character(mag_cliff(cd[1])),
             OR_misto = m$tab$OR, OR_inf = m$tab$IC95_inf, OR_sup = m$tab$IC95_sup, OR_p = m$tab$p,
             metodo = m$metodo,
             projetos_comparaveis = nrow(proj),
             projetos_mediana_s_maior = sum(proj$med_s > proj$med_c),
             projetos_mediana_empate = sum(proj$med_s == proj$med_c),
             projetos_media_s_maior = sum(proj$mean_s > proj$mean_c))
}

# ================================================================ RQ2
qp2_uni <- function(x, rotulo = "main", y = "buggy", so_sem_erro = FALSE) {
  rbindlist(lapply(QP2_SMELLS, function(s) {
    b <- if (so_sem_erro) base13(x) else base_smell(x, s)
    v <- paste0("s_", s)
    m <- ajusta(as.formula(paste(y, "~", v, "+ (1|repo)")), b, v)
    cbind(data.table(analise = rotulo, smell = s, grupo = ifelse(s %in% DESIGN, "design", "implementation"),
                     n_com = sum(b[[v]] == 1), pct_buggy_com = 100 * mean(b[get(v) == 1][[y]]),
                     pct_buggy_sem = 100 * mean(b[get(v) == 0][[y]]),
                     projetos_com = uniqueN(b[get(v) == 1, repo])),
          m$tab[, .(OR, IC95_inf, IC95_sup, p, metodo, n, n_buggy)])
  }))[, p_holm := p.adjust(p, "holm")][]
}

qp2_ajustado <- function(x, rotulo = "main", y = "buggy") {
  b <- base13(x); b[, z_loc := zlog(loc_T)]; b[, z_churn := zlog(churn_24m_antes_T)]
  vs <- paste0("s_", QP2_SMELLS)
  f <- as.formula(paste(y, "~", paste(c(vs, "z_loc", "z_churn"), collapse = " + "), "+ (1|repo)"))
  m <- ajusta(f, b, c(vs, "z_loc", "z_churn"))
  t <- m$tab; t[, analise := rotulo]
  t[termo %in% vs, p_holm := p.adjust(p, "holm")]
  vf <- if (m$metodo == "glmer") vif_merMod(m$fit) else NA
  t[, VIF := if (length(vf) > 1) vf[termo] else NA_real_]
  t[, aviso := m$aviso][]
}

# ================================================================ RQ3
qp3 <- function(x, corte = 10, rotulo = "main", y = "buggy") {
  b <- base13(x); b[, smelly := get(paste0("smelly_gt", corte))]
  b[, z_loc := zlog(loc_T)]; b[, z_churn := zlog(churn_24m_antes_T)]; b[, z_ndet := zlog(n_det)]
  m0 <- ajusta(as.formula(paste(y, "~ smelly + (1|repo)")), b, "smelly")
  m1 <- ajusta(as.formula(paste(y, "~ smelly + z_loc + z_churn + (1|repo)")), b,
               c("smelly", "z_loc", "z_churn"))
  m2 <- ajusta(as.formula(paste(y, "~ z_ndet + z_loc + z_churn + (1|repo)")), b,
               c("z_ndet", "z_loc", "z_churn"))
  v1 <- if (m1$metodo == "glmer") vif_merMod(m1$fit) else NA
  v2 <- if (m2$metodo == "glmer") vif_merMod(m2$fit) else NA
  rbind(
    cbind(data.table(analise = rotulo, corte = paste0(">", corte), y = y, modelo = "no covariates"), m0$tab, VIF = NA_real_),
    cbind(data.table(analise = rotulo, corte = paste0(">", corte), y = y, modelo = "main: smelly + LOC + churn"), m1$tab,
          VIF = if (length(v1) > 1) v1[m1$tab$termo] else NA_real_),
    cbind(data.table(analise = rotulo, corte = paste0(">", corte), y = y, modelo = "secondary: n_det + LOC + churn"), m2$tab,
          VIF = if (length(v2) > 1) v2[m2$tab$termo] else NA_real_))
}

# ================================================================= run
log_txt <- file(file.path(SAIDA, "log_analise.txt"), open = "wt")
msg <- function(...) { s <- paste0(...); cat(s, "\n"); cat(s, "\n", file = log_txt) }
t0 <- Sys.time()
msg("Input: ", ENTRADA, "  included rows: ", nrow(d), "  RQ1/RQ3 base: ", nrow(base13(d)))

# ===== descriptives
desc <- d[, .(arquivos = .N, base13 = sum(dpy_erro == "nenhum"), buggy = sum(buggy),
              pct_buggy = round(100 * mean(buggy), 1),
              pct_smelly = round(100 * mean(smelly_gt10[dpy_erro == "nenhum"]), 1),
              loc_mediana = as.numeric(median(loc_T)), churn_mediana = as.numeric(median(churn_24m_antes_T))),
          by = .(repo, dominio, origem)][order(repo)]
fwrite(desc, file.path(SAIDA, "descritiva_projetos.csv"))
prev <- rbindlist(lapply(c(QP2_SMELLS, "missing_default"), function(s) {
  b <- base_smell(d, s); v <- paste0("s_", s)
  data.table(smell = s, base = nrow(b), arquivos = sum(b[[v]]), pct = round(100 * mean(b[[v]]), 2),
             projetos = uniqueN(b[get(v) == 1, repo]),
             top2_pct = round(100 * sum(head(sort(table(b[get(v) == 1, as.character(repo)]), decreasing = TRUE), 2)) / max(1, sum(b[[v]])), 1))
}))
fwrite(prev, file.path(SAIDA, "prevalencia_smells.csv"))

# ===== main analyses
r1 <- qp1(d); fwrite(r1, file.path(SAIDA, "qp1_principal.csv"))
msg("RQ1 done")
r2 <- qp2_uni(d); fwrite(r2, file.path(SAIDA, "qp2_univariado.csv"))
r2a <- qp2_ajustado(d); fwrite(r2a, file.path(SAIDA, "qp2_ajustado.csv"))
msg("RQ2 done")
r3 <- qp3(d); fwrite(r3, file.path(SAIDA, "qp3_principal.csv"))
msg("RQ3 done")

# ===== sensitivity analyses
sens <- list(
  "S1 no DPy errors"             = list(x = d[dpy_erro == "nenhum"], sem_erro = TRUE),
  "S2 no networkx and Flexget"   = list(x = d[!repo %in% POUCAS_EXCL]),
  "S5 latent bugs (buggy_ate_T)" = list(x = d, y = "buggy_ate_T"),
  "S6 no projects with <10 fixes" = list(x = d[poucas_correcoes == 0]),
  "S7 funnel projects only"     = list(x = d[amostra_funil == 1])
)
s1 <- list(); s2 <- list(); s3 <- list()
for (nm in names(sens)) {
  a <- sens[[nm]]; y <- if (is.null(a$y)) "buggy" else a$y
  s1[[nm]] <- qp1(a$x, rotulo = nm, y = y)
  s2[[nm]] <- qp2_uni(a$x, rotulo = nm, y = y, so_sem_erro = isTRUE(a$sem_erro))
  s3[[nm]] <- qp3(a$x, rotulo = nm, y = y)
  msg(nm, " done")
}
for (k in c(0, 5, 20)) {
  nm <- paste0("S4 cut-off >", k)
  s1[[nm]] <- qp1(d, corte = k, rotulo = nm)
  s3[[nm]] <- qp3(d, corte = k, rotulo = nm)
  msg(nm, " done")
}
fwrite(rbindlist(c(list(r1), s1), fill = TRUE), file.path(SAIDA, "sens_qp1.csv"))
fwrite(rbindlist(c(list(r2), s2), fill = TRUE), file.path(SAIDA, "sens_qp2.csv"))
fwrite(rbindlist(c(list(r3), s3), fill = TRUE), file.path(SAIDA, "sens_qp3.csv"))

# ===== S3, leaving one project out at a time for the rare smells
lopo <- rbindlist(lapply(RAROS, function(s) {
  b <- base_smell(d, s); v <- paste0("s_", s)
  projs <- as.character(unique(b[get(v) == 1, repo]))
  rbindlist(lapply(projs, function(p) {
    m <- ajusta(as.formula(paste("buggy ~", v, "+ (1|repo)")), b[repo != p], v)
    cbind(data.table(smell = s, projeto_removido = p, arquivos_removidos = sum(b[repo == p][[v]])), m$tab)
  }))
}))
fwrite(lopo, file.path(SAIDA, "sens_s3_lopo.csv"))
lopo_res <- lopo[, .(projetos = .N, OR_min = min(OR), OR_max = max(OR), p_max = max(p),
                     n_p_menor_005 = sum(p < .05), pior_caso = projeto_removido[which.max(p)]), by = smell]
fwrite(lopo_res, file.path(SAIDA, "sens_s3_lopo_resumo.csv"))
msg("S3 done")

msg("Total time: ", round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1), " min")
close(log_txt)
writeLines(capture.output(sessionInfo()), file.path(SAIDA, "sessionInfo.txt"))

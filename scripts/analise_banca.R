# Post hoc analyses S11 and S12, added after the examining committee (banca) reviewed the thesis in December 2026.
#   S11 refits RQ1 (no covariates) and the RQ3 main model with the buggy labels of 6 and 12 month windows,
#       built by janelas_szz.py.
#   S12 drops churn from the RQ3 main model. Churn before T may partly result from smells that were already there,
#       so adjusting for it could remove part of the effect of smells. A model with churn and no size is also fitted
#       for comparison.
# Same base, transformations and estimator as analise.R (32,462 files without DPy errors, glmer with bobyqa).
#   Rscript analise_banca.R ../data ../results/posthoc
# Packages lme4, data.table (R 4.3). Runtime about 3 min.
suppressPackageStartupMessages({ library(lme4); library(data.table) })
args <- commandArgs(trailingOnly = TRUE)
DD <- if (length(args) > 0) args[1] else "../data"
OUT <- if (length(args) > 1) args[2] else "../results/posthoc"
dir.create(OUT, showWarnings = FALSE, recursive = TRUE)

d <- fread(file.path(DD, "dataset_arquivos.csv"), na.strings = "")[incluido == 1]
j <- fread(file.path(DD, "buggy_janelas.csv"))
d <- merge(d, j, by = c("repo", "arquivo"), all.x = TRUE)
stopifnot(!anyNA(d$buggy_6m), all(d$buggy_24m == d$buggy))

zlog <- function(x) { y <- log1p(x); (y - mean(y)) / sd(y) }
b <- d[dpy_erro == "nenhum"]
b[, `:=`(z_loc = zlog(loc_T), z_churn = zlog(churn_24m_antes_T), smelly = smelly_gt10)]
ctl <- glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))

ajusta <- function(analise, f, y) {
  m <- glmer(as.formula(f), data = b, family = binomial, control = ctl)
  co <- summary(m)$coefficients
  data.table(analise = analise, desfecho = y, modelo = f, termo = rownames(co),
             OR = exp(co[, 1]), IC95_inf = exp(co[, 1] - qnorm(0.975) * co[, 2]),
             IC95_sup = exp(co[, 1] + qnorm(0.975) * co[, 2]), p = co[, 4],
             n = nrow(b), n_buggy = sum(b[[y]]), singular = isSingular(m))[termo != "(Intercept)"]
}

res <- rbindlist(list(
  ajusta("reference, no covariates", "buggy ~ smelly + (1|repo)", "buggy"),
  ajusta("reference, RQ3 main model", "buggy ~ smelly + z_loc + z_churn + (1|repo)", "buggy"),
  ajusta("S12 size only", "buggy ~ smelly + z_loc + (1|repo)", "buggy"),
  ajusta("S12 churn only", "buggy ~ smelly + z_churn + (1|repo)", "buggy"),
  ajusta("S11 6 months, no covariates", "buggy_6m ~ smelly + (1|repo)", "buggy_6m"),
  ajusta("S11 6 months, RQ3 main model", "buggy_6m ~ smelly + z_loc + z_churn + (1|repo)", "buggy_6m"),
  ajusta("S11 12 months, no covariates", "buggy_12m ~ smelly + (1|repo)", "buggy_12m"),
  ajusta("S11 12 months, RQ3 main model", "buggy_12m ~ smelly + z_loc + z_churn + (1|repo)", "buggy_12m")
))
fwrite(res, file.path(OUT, "s11_s12_modelos.csv"))

cat("OR of smelly in each model\n")
print(res[termo == "smelly", .(analise, OR = round(OR, 2), IC95_inf = round(IC95_inf, 2),
                               IC95_sup = round(IC95_sup, 2), p = signif(p, 3), singular)], row.names = FALSE)
cat("\nShare of buggy files by window (base of RQ1 and RQ3)\n")
print(b[, .(arquivos = .N, buggy_6m = round(100 * mean(buggy_6m), 1), buggy_12m = round(100 * mean(buggy_12m), 1),
            buggy_24m = round(100 * mean(buggy), 1))], row.names = FALSE)
writeLines(capture.output(sessionInfo()), file.path(OUT, "sessionInfo_banca.txt"))

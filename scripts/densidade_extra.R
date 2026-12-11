# Alternative specifications of bug density for RQ1 (post hoc). Poisson vs. negative binomial with a log(LOC)
# offset, elasticity of bug introducing commits to LOC within each group, and local elasticity from a spline.
#   Rscript densidade_extra.R ../data > ../results/posthoc/densidade_extra.txt
suppressPackageStartupMessages({ library(data.table); library(glmmTMB); library(lme4); library(splines) })
args <- commandArgs(trailingOnly = TRUE)
d <- fread(file.path(args[1], "dataset_arquivos.csv"), na.strings = "")[incluido == 1 & dpy_erro == "nenhum"]
d[, `:=`(repo = factor(repo), l_loc = log1p(loc_T), lr = log(loc_T), l_churn = log1p(churn_24m_antes_T))]
out <- list()
g <- function(m, term, lab) { co <- summary(m)$coefficients$cond; data.table(lab, term, est = co[term, 1], RR = exp(co[term, 1]),
  lo = exp(co[term, 1] - 1.96 * co[term, 2]), hi = exp(co[term, 1] + 1.96 * co[term, 2]), p = co[term, 4]) }
m1 <- glmmTMB(n_introdutores ~ smelly_gt10 + offset(lr) + ns(l_churn, 5) + (1|repo), data = d, family = nbinom2)
out[[1]] <- g(m1, "smelly_gt10", "NB offset + spline churn")
m2 <- glmmTMB(n_introdutores ~ smelly_gt10 + offset(lr) + (1|repo), data = d, family = poisson)
out[[2]] <- g(m2, "smelly_gt10", "Poisson offset")
m3 <- glmmTMB(n_introdutores ~ lr + smelly_gt10 + (1|repo), data = d, family = nbinom2)
out[[3]] <- g(m3, "lr", "NB elasticity with smelly in model"); out[[4]] <- g(m3, "smelly_gt10", "NB log-LOC free slope: smelly")
for (grp in 0:1) { m <- glmmTMB(n_introdutores ~ lr + (1|repo), data = d[smelly_gt10 == grp], family = nbinom2)
  out[[length(out) + 1]] <- g(m, "lr", paste("NB elasticity within smelly =", grp)) }
# local elasticity from the spline model, d log(mu)/d log(LOC) at LOC quantiles
m5 <- glmmTMB(n_introdutores ~ ns(lr, 5) + (1|repo), data = d, family = nbinom2)
q <- quantile(d$loc_T, c(.1, .25, .5, .75, .9)); h <- 0.05
nd <- data.table(lr = c(log(q) - h, log(q) + h), repo = NA)
pr <- predict(m5, newdata = nd, type = "link", re.form = NA, allow.new.levels = TRUE)
el <- (pr[(length(q) + 1):(2 * length(q))] - pr[1:length(q)]) / (2 * h)
print(rbindlist(out)); print(data.table(LOC = q, local_elasticity = el))

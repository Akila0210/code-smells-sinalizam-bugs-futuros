# Numbers quoted in the text of the paper that no table holds (Sections III to VI).
#   Rscript numeros_texto.R ../data > ../results/numeros_texto.txt
# Packages data.table, jsonlite (R 4.3). Runtime a few seconds.
suppressPackageStartupMessages({ library(data.table); library(jsonlite) })
options(width = 150)
DD <- commandArgs(trailingOnly = TRUE)[1]
pct <- function(a, b, k = 1) sprintf(paste0("%.", k, "f%%"), 100 * a / b)
say <- function(...) cat(..., "\n", sep = "")
sec <- function(t) cat("\n== ", t, "\n", sep = "")

d   <- fread(file.path(DD, "dataset_arquivos.csv"), na.strings = "")
szz <- fread(file.path(DD, "szz", "szz_resumo_projetos.csv"))
am  <- fread(file.path(DD, "sample", "amostra_final.csv"))
ord <- fread(file.path(DD, "selection", "ordem_ampliacao_v3.csv"))
inc <- d[incluido == 1]
b13 <- inc[dpy_erro == "nenhum"]

sec("III-A Project selection")
say("projects per domain: ", paste(names(table(am$dominio)), table(am$dominio), collapse = ", "))
say("funnel projects (S7): ", uniqueN(d[amostra_funil == 1, repo]))
out <- ord[grepl("^out", situacao)]
say("drawn projects removed by criterion (d): ", nrow(out[grepl("\\(d\\)", situacao)]),
    " (no closed issues: ", nrow(out[grepl("\\(d\\) 0 closed", situacao)]), ")")
say("drawn projects replaced, DPy does not finish: ", nrow(out[grepl("DPy does not finish", situacao)]),
    " (sphinx, from the initial list, makes six)")
say("drawn projects replaced after manual review, generated code: ", nrow(out[grepl("generated code \\(\\d", situacao)]),
    ", copied code: ", nrow(out[grepl("copied", situacao)]), ", above the cap: ", nrow(out[grepl("above the cap", situacao)]))
np <- d[, .N, by = repo][order(-N)]
say("largest project: ", np$repo[1], " with ", np$N[1], " files (", pct(np$N[1], nrow(d)), ")")
say("files of the production filter correction: ", sum(!is.na(d$fora_recorte)), " (", pct(sum(!is.na(d$fora_recorte)), nrow(d)), ")")

sec("III-B Snapshot and window")
say("production files at T: ", nrow(d), "   LOC: ", sprintf("%.1f", sum(d$loc_T) / 1e6), " million")

sec("III-C Smell detection")
cmp <- stream_in(file(file.path(DD, "dpy", "comparacao_v1_v2_utf8.jsonl")), verbose = FALSE)
say("files DPy could not decode in the first run: ", sum(cmp$charmap_v1), " (", pct(sum(cmp$charmap_v1), nrow(d)), ")",
    "   after the UTF-8 run: ", sum(cmp$charmap_v2))
say("files readable in both runs with identical reports: ", pct(sum(cmp$sem_erro_v1) - sum(cmp$arqs_dif), sum(cmp$sem_erro_v1), 2))
say("analyzed files with the NoneType error: ", inc[dpy_erro == "nonetype", .N], " (", pct(inc[dpy_erro == "nonetype", .N], nrow(inc)), ")",
    "   files with a syntax error: ", d[dpy_erro == "sintaxe", .N])

sec("III-D Bug identification")
say("commits in the window: ", sum(szz$commits_na_janela), "   matching a fix term: ", sum(szz$assunto_com_termo),
    "   cosmetic or release: ", sum(szz$excluidos_cosmeticos), "   fixes: ", sum(szz$fix_commits),
    "   pairs: ", sum(szz$pares))
say("ghost fixes: ", pct(sum(szz$ghost), sum(szz$fix_commits)), " (project median ", sprintf("%.1f%%", 100 * median(szz$taxa_ghost)), ")")
say("buggy files: ", sum(d$buggy), " of ", nrow(d), " (", pct(sum(d$buggy), nrow(d)), ")",
    "   latent: ", sum(d$buggy_ate_T), " (", pct(sum(d$buggy_ate_T), nrow(d)), ")")
say("buggy files that are buggy only through introducers made after T: ",
    pct(d[buggy == 1 & buggy_ate_T == 0, .N], sum(d$buggy)))
say("projects with fewer than ten fixes: ", sum(szz$fix_commits < 10))
say("files touched by a fix that are buggy: ", pct(d[n_fix_commits > 0 & buggy == 1, .N], d[n_fix_commits > 0, .N]))
# buggy labels of the RQ1/RQ3 base that rest only on fixes touching more than ten production files
fx <- rbindlist(lapply(list.files(file.path(DD, "szz"), "_fix_commits.csv$", full.names = TRUE), function(f)
  fread(f, colClasses = list(character = "fix"))[, pasta := sub("_fix_commits.csv$", "", basename(f))]))
pr <- rbindlist(lapply(list.files(file.path(DD, "szz"), "_pares.csv$", full.names = TRUE), function(f)
  fread(f, colClasses = list(character = c("fix", "introdutor", "arquivo_T")))[, pasta := sub("_pares.csv$", "", basename(f))]))
pr <- merge(pr, fx[, .(pasta, fix, massa = arquivos_producao > 10)], by = c("pasta", "fix"))
b13[, pasta := gsub("/", "_", repo)]
lab <- merge(b13[buggy == 1, .(pasta, arquivo)], pr[, .(so_massa = all(massa)), by = .(pasta, arquivo = arquivo_T)],
             by = c("pasta", "arquivo"))
say("fixes touching more than ten production files: ", sum(fx$arquivos_producao > 10), " (", pct(sum(fx$arquivos_producao > 10), nrow(fx)), ")",
    "   only source of ", pct(sum(lab$so_massa), nrow(lab)), " of the buggy labels in the RQ1/RQ3 base")

sec("III-E Dataset and variables")
say("files without code at T: ", d[loc_T == 0, .N], "   correction files also without code: ", d[!is.na(fora_recorte) & loc_T == 0, .N])
say("analyzed files: ", nrow(inc), "   RQ1/RQ3 base: ", nrow(b13), " (", sprintf("%.1f", sum(b13$loc_T) / 1e6), " million LOC)",
    "   projects in both: ", uniqueN(inc$repo), " and ", uniqueN(b13$repo))
say("smelly with n_det > 0: ", pct(sum(b13$smelly_gt0), nrow(b13)), "   clean files then: ", b13[smelly_gt0 == 0, .N],
    " with median LOC ", median(b13[smelly_gt0 == 0, loc_T]))
say("smelly with n_det > 10: ", pct(sum(b13$smelly_gt10), nrow(b13)))
sm <- c("broken_modularization", "deep_hierarchy", "insufficient_modularization", "multifaceted_abstraction",
        "rebellious_hierarchy", "wide_hierarchy", "complex_conditional", "complex_method", "empty_catch_block",
        "long_lambda_function", "long_identifier", "long_message_chain", "long_method", "long_parameter_list",
        "long_statement", "magic_number", "missing_default")
tot <- sapply(sm, function(s) sum(b13[[paste0("n_", s)]], na.rm = TRUE))
top <- sort(tot / sum(tot), decreasing = TRUE)[1:4]
say("share of all detections (RQ1/RQ3 base): ", paste(sprintf("%s %.1f%%", names(top), 100 * top), collapse = ", "),
    "   together ", sprintf("%.1f%%", 100 * sum(top)))

sec("III-F Statistical analysis")
pb <- b13[, .(p = mean(buggy)), by = repo]
say("buggy files per project (RQ1/RQ3 base): median ", sprintf("%.1f%%", 100 * median(pb$p)),
    ", range ", sprintf("%.1f%%", 100 * min(pb$p)), " to ", sprintf("%.1f%%", 100 * max(pb$p)))

sec("RQ1 (Table II and text)")
b13[, grupo := ifelse(smelly_gt10 == 1, "smelly", "clean")]
t2 <- b13[, .(files = .N, buggy = sprintf("%.1f%%", 100 * mean(buggy)), median_LOC = median(loc_T),
              median_churn = median(churn_24m_antes_T), zero_density = sprintf("%.1f%%", 100 * mean(densidade_kloc == 0)),
              mean_density = sprintf("%.1f", mean(densidade_kloc)),
              median_density_buggy = sprintf("%.1f", median(densidade_kloc[buggy == 1]))), by = grupo]
print(t2[order(-files)], row.names = FALSE)
say("risk ratio of buggy, smelly vs clean: ", sprintf("%.1f", b13[smelly_gt10 == 1, mean(buggy)] / b13[smelly_gt10 == 0, mean(buggy)]))
pq <- b13[smelly_gt10 == 0 & buggy == 1 & loc_T <= 10]
say("buggy clean files with at most 10 LOC: ", nrow(pq), ", mean density ", round(mean(pq$densidade_kloc)))
say("mean density among files with at least 50 LOC, smelly ", sprintf("%.1f", b13[smelly_gt10 == 1 & loc_T >= 50, mean(densidade_kloc)]),
    " vs clean ", sprintf("%.1f", b13[smelly_gt10 == 0 & loc_T >= 50, mean(densidade_kloc)]))

sec("RQ2 (text)")
u <- fread(file.path(DD, "..", "results", "qp2_univariado.csv"))
say("median per smell OR, implementation ", sprintf("%.2f", median(u[grupo == "implementation", OR])),
    ", design ", sprintf("%.2f", median(u[grupo == "design", OR])))

sec("RQ3 (text)")
say("Spearman correlation of log(1+LOC) and log(1+n_det): ",
    sprintf("%.2f", cor(log1p(b13$loc_T), log1p(b13$n_det), method = "spearman")))
zlog <- function(x) { y <- log1p(x); (y - mean(y)) / sd(y) }
b13[, `:=`(z_loc = zlog(loc_T), z_churn = zlog(churn_24m_antes_T), repo = factor(repo))]
fe <- glm(buggy ~ smelly_gt10 + z_loc + z_churn + repo, data = b13, family = binomial)
co <- summary(fe)$coefficients["smelly_gt10", ]
say("logistic model with a fixed effect per project, OR of smelly: ",
    sprintf("%.2f [%.2f, %.2f]", exp(co[1]), exp(co[1] - 1.96 * co[2]), exp(co[1] + 1.96 * co[2])))

sec("VI Threats to validity")
say("buggy rate of the analyzed files with the NoneType error: ", pct(inc[dpy_erro == "nonetype", sum(buggy)], inc[dpy_erro == "nonetype", .N]),
    " vs the RQ1/RQ3 base: ", pct(sum(b13$buggy), nrow(b13)))

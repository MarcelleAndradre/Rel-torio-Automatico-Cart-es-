-- 02_views.sql
-- Consultas prontas que alimentam os dashboards. O ano de referência é 2026 e o mês atual é novembro.

DROP VIEW IF EXISTS vw_consumo_mensal;
CREATE VIEW vw_consumo_mensal AS
SELECT loja,
       CAST(substr(data, 1, 4) AS INTEGER) AS ano,
       CAST(substr(data, 6, 2) AS INTEGER) AS mes,
       ROUND(SUM(valor), 2) AS valor
FROM tr_transacoes
GROUP BY loja, ano, mes;

DROP VIEW IF EXISTS vw_consumo_mensal_geral;
CREATE VIEW vw_consumo_mensal_geral AS
SELECT ano, mes, ROUND(SUM(valor), 2) AS valor
FROM vw_consumo_mensal
GROUP BY ano, mes;

DROP VIEW IF EXISTS vw_resumo_loja;
CREATE VIEW vw_resumo_loja AS
SELECT
    l.codigo AS loja,
    l.nome AS nome,
    l.cidade AS cidade,
    ROUND(COALESCE((SELECT SUM(t.valor) FROM tr_transacoes t
                    WHERE t.loja = l.codigo AND substr(t.data, 1, 4) = '2026'), 0), 2) AS consumido_2026,
    ROUND(COALESCE((SELECT SUM(t.valor) FROM tr_transacoes t
                    WHERE t.loja = l.codigo AND substr(t.data, 1, 7) = '2026-11'), 0), 2) AS consumido_nov_2026,
    ROUND(COALESCE((SELECT SUM(t.valor) FROM tr_transacoes t
                    WHERE t.loja = l.codigo AND substr(t.data, 1, 4) = '2025'
                      AND CAST(substr(t.data, 6, 2) AS INTEGER) <= 11), 0), 2) AS consumido_jan_nov_2025,
    ROUND(COALESCE((SELECT SUM(r.valor) FROM tr_recargas r
                    JOIN dim_cartao c ON c.cartao = r.cartao
                    WHERE c.loja = l.codigo AND substr(r.data, 1, 4) = '2026'), 0), 2) AS creditado_2026,
    (SELECT COUNT(*) FROM tr_transacoes t
     WHERE t.loja = l.codigo AND substr(t.data, 1, 4) = '2026'
       AND COALESCE(t.tem_comprovante, 0) = 0) AS pendentes_qtd_2026,
    ROUND(COALESCE((SELECT SUM(t.valor) FROM tr_transacoes t
                    WHERE t.loja = l.codigo AND substr(t.data, 1, 4) = '2026'
                      AND COALESCE(t.tem_comprovante, 0) = 0), 0), 2) AS pendentes_valor_2026
FROM dim_loja l;

DROP VIEW IF EXISTS vw_cartao;
CREATE VIEW vw_cartao AS
SELECT
    c.cartao,
    c.loja,
    c.portador,
    c.mascara,
    ROUND(COALESCE((SELECT SUM(t.valor) FROM tr_transacoes t
                    WHERE t.cartao = c.cartao AND substr(t.data, 1, 4) = '2026'), 0), 2) AS consumido_2026,
    ROUND(COALESCE((SELECT SUM(r.valor) FROM tr_recargas r
                    WHERE r.cartao = c.cartao AND substr(r.data, 1, 4) = '2026'), 0), 2) AS creditado_2026
FROM dim_cartao c;

DROP VIEW IF EXISTS vw_fornecedor_loja;
CREATE VIEW vw_fornecedor_loja AS
SELECT loja, fornecedor, categoria,
       ROUND(SUM(valor), 2) AS valor_2026,
       COUNT(*) AS qtd_2026
FROM tr_transacoes
WHERE substr(data, 1, 4) = '2026'
GROUP BY loja, fornecedor, categoria
ORDER BY loja, valor_2026 DESC;

DROP VIEW IF EXISTS vw_fornecedor_geral;
CREATE VIEW vw_fornecedor_geral AS
SELECT fornecedor, categoria,
       ROUND(SUM(valor), 2) AS valor_2026,
       COUNT(*) AS qtd_2026
FROM tr_transacoes
WHERE substr(data, 1, 4) = '2026'
GROUP BY fornecedor, categoria
ORDER BY valor_2026 DESC;

DROP VIEW IF EXISTS vw_categoria_loja;
CREATE VIEW vw_categoria_loja AS
SELECT loja, categoria, ROUND(SUM(valor), 2) AS valor_2026
FROM tr_transacoes
WHERE substr(data, 1, 4) = '2026'
GROUP BY loja, categoria;

DROP VIEW IF EXISTS vw_pendencias;
CREATE VIEW vw_pendencias AS
SELECT loja, data, cartao, fornecedor, valor
FROM tr_transacoes
WHERE substr(data, 1, 4) = '2026'
  AND COALESCE(tem_comprovante, 0) = 0
ORDER BY loja, data;

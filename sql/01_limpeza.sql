-- 01_limpeza.sql
-- Transforma as tabelas stg_* (brutas, todas em texto) em tabelas limpas (tr_*) e dimensões (dim_*).
-- Problemas tratados:
--   * datas em dd/mm/aaaa e aaaa-mm-dd  -> aaaa-mm-dd
--   * valores em 1.234,56 / R$ 1.234,56 / 1234.56 / -45,90  -> número real
--   * comprovante em Sim / S / sim / Não / Nao / N / vazio  -> 1, 0 ou NULL
--   * loja com espaço ou minúscula -> código limpo
--   * fornecedor escrito de vários jeitos -> nome canônico pelo de-para
--   * fornecedor vazio -> "NÃO INFORMADO"; fornecedor fora do de-para -> "Sem categoria"
--   * linhas duplicadas (mesmo id) -> uma só
--   * linhas com loja ou cartão desconhecido, ou valor inválido -> removidas
-- UPPER_PT é uma função Python registrada em construir_banco.py: o UPPER do SQLite
-- só converte letras sem acento, e os nomes têm acento (Gráfica, Olívia, Não).

DROP TABLE IF EXISTS dim_loja;
CREATE TABLE dim_loja AS
SELECT UPPER_PT(TRIM(codigo)) AS codigo, TRIM(nome) AS nome, TRIM(cidade) AS cidade
FROM stg_lojas;

DROP TABLE IF EXISTS dim_cartao;
CREATE TABLE dim_cartao AS
SELECT UPPER_PT(TRIM(cartao)) AS cartao, UPPER_PT(TRIM(loja)) AS loja,
       TRIM(portador) AS portador, TRIM(mascara) AS mascara
FROM stg_cartoes;

DROP TABLE IF EXISTS dim_fornecedor;
CREATE TABLE dim_fornecedor AS
SELECT UPPER_PT(TRIM(nome_bruto)) AS nome_bruto, TRIM(nome_canonico) AS nome_canonico,
       TRIM(categoria) AS categoria
FROM stg_fornecedores_de_para
GROUP BY UPPER_PT(TRIM(nome_bruto));

DROP TABLE IF EXISTS tr_transacoes;
CREATE TABLE tr_transacoes AS
WITH base AS (
    SELECT
        TRIM(id_transacao) AS id_transacao,
        UPPER_PT(TRIM(cartao)) AS cartao,
        UPPER_PT(TRIM(loja)) AS loja,
        CASE WHEN data LIKE '__/__/____'
             THEN substr(data, 7, 4) || '-' || substr(data, 4, 2) || '-' || substr(data, 1, 2)
             ELSE TRIM(data) END AS data,
        UPPER_PT(TRIM(fornecedor)) AS fornecedor_bruto,
        CASE WHEN INSTR(valor, ',') > 0
             THEN CAST(REPLACE(REPLACE(REPLACE(REPLACE(valor, 'R$', ''), ' ', ''), '.', ''), ',', '.') AS REAL)
             ELSE CAST(REPLACE(REPLACE(valor, 'R$', ''), ' ', '') AS REAL) END AS valor,
        CASE WHEN UPPER_PT(TRIM(comprovante)) IN ('SIM', 'S') THEN 1
             WHEN UPPER_PT(TRIM(comprovante)) IN ('NÃO', 'NAO', 'N') THEN 0
             ELSE NULL END AS tem_comprovante
    FROM stg_transacoes
),
sem_duplicados AS (
    SELECT b.*, ROW_NUMBER() OVER (PARTITION BY id_transacao ORDER BY id_transacao) AS rn
    FROM base b
)
SELECT
    d.id_transacao,
    d.cartao,
    d.loja,
    d.data,
    COALESCE(f.nome_canonico, NULLIF(d.fornecedor_bruto, ''), 'NÃO INFORMADO') AS fornecedor,
    CASE WHEN f.categoria IS NOT NULL THEN f.categoria
         WHEN NULLIF(d.fornecedor_bruto, '') IS NULL THEN 'Sem categoria'
         ELSE 'Sem categoria' END AS categoria,
    ROUND(d.valor, 2) AS valor,
    d.tem_comprovante
FROM sem_duplicados d
LEFT JOIN dim_fornecedor f ON f.nome_bruto = d.fornecedor_bruto
WHERE d.rn = 1
  AND d.valor IS NOT NULL
  AND d.loja IN (SELECT codigo FROM dim_loja)
  AND d.cartao IN (SELECT cartao FROM dim_cartao);

DROP TABLE IF EXISTS tr_recargas;
CREATE TABLE tr_recargas AS
WITH base AS (
    SELECT
        UPPER_PT(TRIM(cartao)) AS cartao,
        CASE WHEN data LIKE '__/__/____'
             THEN substr(data, 7, 4) || '-' || substr(data, 4, 2) || '-' || substr(data, 1, 2)
             ELSE TRIM(data) END AS data,
        CASE WHEN INSTR(valor, ',') > 0
             THEN CAST(REPLACE(REPLACE(REPLACE(REPLACE(valor, 'R$', ''), ' ', ''), '.', ''), ',', '.') AS REAL)
             ELSE CAST(REPLACE(REPLACE(valor, 'R$', ''), ' ', '') AS REAL) END AS valor
    FROM stg_recargas
)
SELECT DISTINCT cartao, data, ROUND(valor, 2) AS valor
FROM base
WHERE valor IS NOT NULL
  AND cartao IN (SELECT cartao FROM dim_cartao);

-- Controle de qualidade: quantas linhas sobraram em cada etapa.
DROP TABLE IF EXISTS log_limpeza;
CREATE TABLE log_limpeza (etapa TEXT, linhas INTEGER);
INSERT INTO log_limpeza SELECT 'transações brutas (com duplicados)', COUNT(*) FROM stg_transacoes;
INSERT INTO log_limpeza SELECT 'ids distintos', COUNT(DISTINCT TRIM(id_transacao)) FROM stg_transacoes;
INSERT INTO log_limpeza SELECT 'transações limpas', COUNT(*) FROM tr_transacoes;
INSERT INTO log_limpeza SELECT 'recargas limpas', COUNT(*) FROM tr_recargas;

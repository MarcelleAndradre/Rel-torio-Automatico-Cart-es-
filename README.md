# Cartões corporativos: consumo por loja

Pipeline completo do consumo dos cartões corporativos: dados brutos sujos, limpeza em SQL, validação contra o gabarito, dashboards HTML por loja e panorama geral, e envio por e-mail. Tudo acontece no notebook `notebooks/validacao_cartoes.ipynb`. Os dados são fictícios.

## Fluxo
```
dados/brutos  ->  limpeza em SQL  ->  validação  ->  dashboards/  ->  e-mail
 (sujo)          (sql/)             (gabarito)      (HTML)          (zip único)
```

O notebook faz, nesta ordem:
1. **Dados brutos**: mostra os problemas dos arquivos da operadora.
2. **Carga**: joga os brutos no SQLite, sem limpar.
3. **Limpeza**: roda `sql/01_limpeza.sql` e mostra o log de qualidade.
4. **Views**: roda `sql/02_views.sql`, que alimentam os painéis.
5. **Validação**: compara com o gabarito, mês a mês e por loja.
6. **Dashboards**: gera um painel por loja e o panorama geral em `dashboards/`. Nenhum número é digitado no HTML.
7. **Envio**: um e-mail por loja, com o dashboard dela no corpo da mensagem (sem anexo), pelo Outlook.

## Como rodar
1. Abra `notebooks/validacao_cartoes.ipynb` no VS Code e escolha um kernel Python com `pandas` instalado.
2. Para a etapa 7, tenha o Outlook aberto e logado nesta máquina e instale o pacote `pywin32` (`pip install pywin32`). Os endereços de cada loja ficam em `EMAIL_DAS_LOJAS`, no começo da célula de envio. Enquanto não forem informados, tudo vai para o seu e-mail.
3. Rode as células de cima para baixo. Sem Outlook, a etapa 7 salva um `.eml` por loja em `envio/`. Para não enviar, troque `ENVIAR_EMAIL` para `False`.

O notebook usa um banco próprio (`banco/cartoes_notebook.db`), recriado a cada execução.

## Arquivos
- `dados/brutos/`: transações, cartões, lojas, recargas e de-para de fornecedores, com erros de propósito
- `dados/gabarito/`: o resultado correto, usado na validação
- `sql/01_limpeza.sql`: limpeza, dedup e padronização
- `sql/02_views.sql`: consultas que alimentam os painéis
- `dashboards/`: saída final, um HTML por loja e o panorama geral
- `scripts/gerar_dados.py`: gera os dados fictícios e o gabarito
- `scripts/construir_banco.py`: versão em script da carga e da limpeza, sem notebook (opcional)
- `legado/`: versão antiga, com números digitados no HTML. Mantida só como referência

## Limpeza em SQL (sql/01_limpeza.sql)
| Problema | Tratamento |
|---|---|
| Datas `dd/mm/aaaa` e `aaaa-mm-dd` | padronizadas para `aaaa-mm-dd` |
| Valores `1.234,56`, `R$ 1.234,56`, `1234.56`, `-45,90` | convertidos para número real |
| Comprovante `Sim`, `S`, `sim`, `Não`, `Nao`, `N`, vazio | `1`, `0` ou `NULL` |
| Fornecedor com outro nome (caixa, espaço, abreviação) | nome canônico pelo de-para |
| Fornecedor vazio | `NÃO INFORMADO` |
| Fornecedor fora do de-para | categoria `Sem categoria` |
| Linha duplicada (mesmo id) | mantida uma só |
| Loja ou cartão desconhecido, valor inválido | removidos |

A função `UPPER_PT` (Python) faz as maiúsculas com acento, porque o `UPPER` do SQLite não converte `ã`, `é`, `ç`. Sem ela, `Gráfica` e `GRÁFICA` seriam dois fornecedores diferentes.

## Views para outras ferramentas
As views podem ser lidas por Power BI, Excel ou outro painel. As principais são:
- `vw_consumo_mensal`: consumo por loja, ano e mês
- `vw_resumo_loja`: consumido, creditado, saldo e pendências por loja
- `vw_cartao`: consumo e saldo por portador
- `vw_fornecedor_loja` e `vw_categoria_loja`: quanto cada loja gasta com quem e em quê
- `vw_pendencias`: compras de 2026 sem comprovante

## Próximos passos
- Trocar os CSV de `dados/brutos/` por uma exportação real da operadora, mantendo as colunas. O resto do fluxo não muda.
- Enviar cada `loja_LJ0x.html` ao responsável da loja e o `panorama_geral.html` à gestão.

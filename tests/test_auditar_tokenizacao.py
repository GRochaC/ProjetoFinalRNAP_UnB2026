import unittest

from scripts.auditar_tokenizacao import dividir_tokens


class TokenizerTeste:
    cls_token_id = 101
    sep_token_id = 102

    def num_special_tokens_to_add(self, pair=False):
        return 2

    def __call__(self, texto, **kwargs):
        return {"input_ids": [ord(c) + 1000 for c in texto]}


class TestDividirTokens(unittest.TestCase):
    def test_fronteiras_reconstroem_todos_tokens_sem_repeticao(self):
        tokenizer = TokenizerTeste()
        for tamanho, quantidade in ((1, 1), (509, 1), (510, 1), (511, 2), (1020, 2), (1021, 3)):
            with self.subTest(tamanho=tamanho):
                texto = ("Abç\n " * 205)[:tamanho]
                blocos, pesos = dividir_tokens(tokenizer, texto)
                self.assertEqual(len(blocos), quantidade)
                self.assertEqual(sum(pesos), tamanho)
                reconstruido = []
                for bloco, peso in zip(blocos, pesos):
                    ids = bloco["input_ids"]
                    self.assertLessEqual(len(ids), 512)
                    self.assertEqual(ids[0], 101)
                    self.assertEqual(ids[-1], 102)
                    self.assertEqual(len(ids) - 2, peso)
                    self.assertEqual(bloco["attention_mask"], [1] * len(ids))
                    self.assertEqual(bloco["token_type_ids"], [0] * len(ids))
                    reconstruido.extend(ids[1:-1])
                self.assertEqual(reconstruido, tokenizer(texto)["input_ids"])

    def test_rejeita_entrada_vazia_e_limite_sem_espaco(self):
        with self.assertRaises(ValueError):
            dividir_tokens(TokenizerTeste(), "")
        with self.assertRaises(ValueError):
            dividir_tokens(TokenizerTeste(), "texto", limite=2)


if __name__ == "__main__":
    unittest.main()

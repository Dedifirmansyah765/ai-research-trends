import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "data-pipeline", "topic_model"))
import assign_topics as T


class FakeUmap:
    def transform(self, x):
        return x


def predict(hdb, red):
    # label klaster = bagian bulat kolom pertama; negatif -> noise
    lab = np.floor(red[:, 0]).astype(int)
    return np.where(lab < 0, -1, lab), np.ones(len(red))


def models():
    return T.TopicModels(FakeUmap(), None, {0: 5, 1: 7}, FakeUmap(), None, {0: 100, 1: 101})


class Tests(unittest.TestCase):
    def test_two_stage(self):
        # kolom 0: tahap 1; kolom 1 dipakai saat tahap 2 (noise tahap 1 = x0 < 0)
        emb = np.array([[0.5, 0], [1.5, 0], [-1, 1.2], [-1, -3], [2.5, 0]], dtype=float)
        m = models()

        def pred(h, r):
            return predict(h, r)
        topic, st, idx, et = T.assign_two_stage(emb, m, predict_fn=pred, batch=2)
        # tahap 1: x0=0.5->0->5, 1.5->1->7, noise, noise, 2.5->2 (tidak ada di map)->-1
        self.assertEqual(topic.tolist(), [5, 7, -1, -1, -1])
        self.assertEqual(idx.tolist(), [2, 3, 4])
        # tahap 2 memakai kolom 0 dari emb[idx]: -1 -> noise, -1 -> noise, 2.5 -> 2 tidak ada di map -> -1
        self.assertEqual(et.tolist(), [-1, -1, -1])

    def test_stage2_assigns(self):
        class U2:
            def transform(self, x):
                return np.abs(x)
        m = T.TopicModels(FakeUmap(), None, {0: 5}, U2(), None, {0: 100, 1: 101})
        emb = np.array([[-1.2, 0], [-0.4, 0], [0.5, 0]], dtype=float)
        topic, _, idx, et = T.assign_two_stage(emb, m, predict_fn=predict)
        self.assertEqual(topic.tolist(), [-1, -1, 5])
        self.assertEqual(idx.tolist(), [0, 1])
        self.assertEqual(et.tolist(), [101, 100])

    def test_empty(self):
        t, s, i, e = T.assign_two_stage(np.empty((0, 3)), models(), predict_fn=predict)
        self.assertEqual((len(t), len(s), len(i), len(e)), (0, 0, 0, 0))

    def test_validate(self):
        m = models()
        self.assertAlmostEqual(T.validate_assignment(np.array([5, 7, -1]), np.array([100]), m), 1 / 3)
        with self.assertRaises(ValueError):
            T.validate_assignment(np.array([5, 9]), np.array([]), m)
        with self.assertRaises(ValueError):
            T.validate_assignment(np.array([5, 7]), np.array([999]), m)
        with self.assertRaises(ValueError):
            T.validate_assignment(np.full(200, -1), np.array([]), m)

    def test_embed_params(self):
        class M:
            def encode(self, texts, **kw):
                self.kw = kw
                return np.zeros((len(texts), 4))
        mm = M()
        out = T.embed_abstracts(["a", "b"], model=mm)
        self.assertEqual(out.shape, (2, 4))
        self.assertEqual((mm.kw["batch_size"], mm.kw["convert_to_numpy"]), (128, True))


if __name__ == "__main__":
    unittest.main()

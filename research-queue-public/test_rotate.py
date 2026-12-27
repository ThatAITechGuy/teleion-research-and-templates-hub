import unittest
import rotate


class RotationTests(unittest.TestCase):
    def test_queue(self):
        tasks=rotate.load()
        self.assertGreaterEqual(len(tasks),4)
        chosen=rotate.select(tasks,[],'2026-12-27')
        self.assertEqual(len(chosen),4)
        self.assertEqual({q['id'][0] for q in chosen},{'M','T'})

    def test_review(self):
        rows=[dict(id='T'+str(i),lane=str(i)) for i in range(5)]
        rows.append(dict(id='M1',lane='stories'))
        history=[dict(id='T0',state='review',due='2026-12-26'),
                 dict(id='T1',state='retired',due='2026-12-01'),
                 dict(id='T2',state='review',due='2027-01-01')]
        result=rotate.select(rows,history,'2026-12-27')
        self.assertEqual({q['id'] for q in result},{'T0','T3','T4','M1'})
        self.assertEqual(len(rotate.select(rows,history,'2026-12-27',1)),1)


if __name__=='__main__':
    unittest.main()

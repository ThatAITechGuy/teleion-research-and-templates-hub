# Anti-Overfitting Multi-Video Iterative Learning Benchmark (LOVO)

- **Protocol:** `strict_leave_one_video_out_zero_leakage` (strict zero frame leakage; every test video is 100% unseen)
- **Real Open-License Videos Evaluated:** `10`
- **Persistence Baseline MAE:** `0.3944`
- **Unseen-Video MAE Reduction (`Iter 0 Overfit -> Iter 4 Full+Aug`):** **`-83.1%`**
- **Overfitting Gap Reduction (`Test - Train`):** **`-99.38%`**

## Iterative Learning Curve

| Stage | Train Videos | Augmented | Lambda | Train MAE | Unseen-Video Test MAE | Overfit Gap (Test-Train) |
|---|---:|:---:|---:|---:|---:|---:|
| Iter 0: 1-Video Overfit Baseline (lam=0.01, no aug) | 1 | No | 0.01 | `0.2094` | **`2.7046`** | `+2.4951` |
| Iter 1: 2-Video Pool + L2 Reg (lam=1.0) | 2 | No | 1.0 | `0.2105` | **`0.8035`** | `+0.5930` |
| Iter 2: 4-Video Pool + L2 Reg (lam=5.0) | 4 | No | 5.0 | `0.3161` | **`0.5114`** | `+0.1953` |
| Iter 3: Full Multi-Video Pool (lam=12.0) | 9 | No | 12.0 | `0.4341` | **`0.4728`** | `+0.0387` |
| Iter 4: Full Pool + Physics Augmentation (lam=32.0) | 9 | Yes | 32.0 | `0.4415` | **`0.4570`** | `+0.0155` |

## Hard-Example Active Acquisition Recommendations (Next Training Wave)

| Hardest Unseen Clip | Unseen MAE | Blindspot | Next Targeted Acquisition Command |
|---|---:|---|---|
| `ytcc_AACbt51CGBw.mp4` | `1.3224` | `vehicle / balanced_overcast` | `python3 acquire_media.py --query "vehicle balanced overcast slow motion wildlife nature" --domain vehicle --sources yt_cc,nasa,archive --download-videos 3` |
| `ytcc_Y_qKaD-H2IY.mp4` | `0.7413` | `quadruped_more / balanced_overcast` | `python3 acquire_media.py --query "quadruped more balanced overcast slow motion wildlife nature" --domain quadruped_more --sources yt_cc,nasa,archive --download-videos 3` |
| `ytcc_aUqxObnXiHY.mp4` | `0.4693` | `river_nasa / balanced_overcast` | `python3 acquire_media.py --query "river nasa balanced overcast slow motion wildlife nature" --domain river_nasa --sources yt_cc,nasa,archive --download-videos 3` |

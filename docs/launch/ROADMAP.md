# Labs and roadmap

No dates promised. Prioritize after release acceptance, based on value, effort, risk and dependencies.

| Work | Value | Effort/risk | Dependency |
| --- | --- | --- | --- |
| Catalog metadata and rights | High | Medium | Human evidence |
| Compatibility and accessibility | High | Medium | Validated builds |
| Documentation and contribution tools | High | Low/medium | Stable schema |
| Original games | Medium/high | Medium | Source and license review |
| External-resource preservation | High | High | Rights and sandbox model |
| macOS and ARM | Medium | High | Toolchains, CI, signing |
| Rust launcher | Research | High | Functional parity and benchmarks |
| Universal Save States | Research | Very high | Engine VM capture/restoration proof |

Labs remains separate: Rust phase 10 is preview only, Python/PySide6 remains product; compare identical workloads, hardware, Ruffle versions and metrics. Universal Save States phase 06 lacks proven full AVM1/AVM2 capture/restoration; native SharedObject persistence is distinct. Other backends and preservation prototypes require isolated tests, clear limitations and a review before integration. Never silently expose experimental functionality in a stable build.

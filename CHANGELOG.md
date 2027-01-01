# Changelog

## [0.4.0](https://github.com/dhiraj-tapkir/fundlens/compare/v0.3.1...v0.4.0) (2027-01-01)


### Features

* **orchestration:** Airflow + Cosmos DAG ([#27](https://github.com/dhiraj-tapkir/fundlens/issues/27)) ([f6ee3f3](https://github.com/dhiraj-tapkir/fundlens/commit/f6ee3f3de6d8a1c608a63f3dcfe55a351fa0eb67))


### Bug Fixes

* **serving:** build-then-swap for the Neon serving tables ([#21](https://github.com/dhiraj-tapkir/fundlens/issues/21)) ([a5bb8c0](https://github.com/dhiraj-tapkir/fundlens/commit/a5bb8c046251b64f32233056b3aff0d357230e78))


### Documentation

* design decisions ([#26](https://github.com/dhiraj-tapkir/fundlens/issues/26)) ([e5e111c](https://github.com/dhiraj-tapkir/fundlens/commit/e5e111cc161d063b98d913261d1cebeaa904db5b))
* README dashboard and automation sections, findings first ([#25](https://github.com/dhiraj-tapkir/fundlens/issues/25)) ([73e5f3b](https://github.com/dhiraj-tapkir/fundlens/commit/73e5f3ba968f01edacf8ec0730f39fcc3e9d5ea2))


### CI and Automation

* rename the test step to include the smoke test ([#24](https://github.com/dhiraj-tapkir/fundlens/issues/24)) ([0f74dab](https://github.com/dhiraj-tapkir/fundlens/commit/0f74dab5ccc2d77f58a10bef6cf25f4035349cfe))

## [0.3.1](https://github.com/dhiraj-tapkir/fundlens/compare/v0.3.0...v0.3.1) (2027-01-01)


### Bug Fixes

* one SEBI category per AMFI label (category_map seed) ([#17](https://github.com/dhiraj-tapkir/fundlens/issues/17)) ([90df872](https://github.com/dhiraj-tapkir/fundlens/commit/90df87275f0aa56863090f8dbd1b661d799578e1))


### Documentation

* restate README after category mapping ([#20](https://github.com/dhiraj-tapkir/fundlens/issues/20)) ([49581c8](https://github.com/dhiraj-tapkir/fundlens/commit/49581c85e4a08852984bbb4d8f4e140b2d5f924e))

## [0.3.0](https://github.com/dhiraj-tapkir/fundlens/compare/v0.2.0...v0.3.0) (2027-01-01)


### Features

* **bot:** /backfill ChatOps ([#14](https://github.com/dhiraj-tapkir/fundlens/issues/14)) ([2fbc051](https://github.com/dhiraj-tapkir/fundlens/commit/2fbc051107f7dfdb21939c362380c3d8413824c2))
* **bot:** failure issues for the daily refresh ([#3](https://github.com/dhiraj-tapkir/fundlens/issues/3)) ([9d817ff](https://github.com/dhiraj-tapkir/fundlens/commit/9d817fffd4cc0bfb9ca6d4d3c1cbf6e218932af8))
* **bot:** weekly digest ([#12](https://github.com/dhiraj-tapkir/fundlens/issues/12)) ([b7e15ae](https://github.com/dhiraj-tapkir/fundlens/commit/b7e15ae0c06ad6355806629b9a62fc2b3c324282))
* connect DuckDB to Neon Object Storage bucket ([f7a4eae](https://github.com/dhiraj-tapkir/fundlens/commit/f7a4eae4d5fd5fc5eece42e7cfd0d1c62137aedc))
* Grafana market pulse dashboard as code, deployed via the Grafana API ([bfb4fa0](https://github.com/dhiraj-tapkir/fundlens/commit/bfb4fa07d7028c2855ef4ad0efb7ce9bc80ac10e))
* Grafana pipeline ops dashboard (freshness, rows per run, dbt timing, recent runs) ([7b674c2](https://github.com/dhiraj-tapkir/fundlens/commit/7b674c2b1a5242300bf0faeaf3b773ecd25dffe8))
* land AMFI data locally with dlt, then append to bronze in the bucket ([9468e89](https://github.com/dhiraj-tapkir/fundlens/commit/9468e89b4a8952207fe98e3e99b3067a2df03813))
* log each pipeline run (rows, dbt models, tests, timing) to serving.pipeline_runs ([108b27b](https://github.com/dhiraj-tapkir/fundlens/commit/108b27b6f687751e49da522a7c68c2d32650d634))
* move lake data to Neon Object Storage with shared lake connector ([2e37e96](https://github.com/dhiraj-tapkir/fundlens/commit/2e37e96dbebae14c70063cb4b1cbb606b0d99869))
* publish dashboard tables to a serving schema in Neon ([065a42e](https://github.com/dhiraj-tapkir/fundlens/commit/065a42e1dc6babd4b289c7b7ff129a030eb27e1a))


### Bug Fixes

* detect NAV rebases (unit splits, face-value changes) and use split-adjusted NAV in marts ([2726206](https://github.com/dhiraj-tapkir/fundlens/commit/2726206b85cc6f8469060ecf7d56e32cb5222616))
* **security:** move the Neon password into PGPASSWORD ([#8](https://github.com/dhiraj-tapkir/fundlens/issues/8)) ([4dffb89](https://github.com/dhiraj-tapkir/fundlens/commit/4dffb89e83aef7d0700eb149c5897eaa1aec95a9))


### Refactoring

* split stg_nav into narrow incremental fact and dim_scheme dimension ([2a9ceb8](https://github.com/dhiraj-tapkir/fundlens/commit/2a9ceb8a61568ca7ae1dd0cbca19d640dd2c9f4c))


### Documentation

* remove completed item from roadmap ([0a2121b](https://github.com/dhiraj-tapkir/fundlens/commit/0a2121bbfaf9d0bd5749af94c2df196c5ae78918))
* restate persistence numbers, add split adjustment, cloud lake and Grafana to README ([114152a](https://github.com/dhiraj-tapkir/fundlens/commit/114152a40e45be312b588850e96d819ad5f27682))
* restore category mapping roadmap item ([9b87515](https://github.com/dhiraj-tapkir/fundlens/commit/9b8751551c353caf5956878185b93e93527574e4))


### CI and Automation

* add daily refresh workflow (load NAVs, incremental dbt build, cached warehouse) ([133f4c2](https://github.com/dhiraj-tapkir/fundlens/commit/133f4c2a92291328252b46f4ef3d418c2620a3ed))
* add PR checks with a fundlens-bot result comment ([#1](https://github.com/dhiraj-tapkir/fundlens/issues/1)) ([558caab](https://github.com/dhiraj-tapkir/fundlens/commit/558caab980dba53d3b674e95847cf9eb53e584e1))
* auto-deploy Grafana dashboards when grafana/ changes ([3b82b11](https://github.com/dhiraj-tapkir/fundlens/commit/3b82b118d1282fac4de4e41330e741254a25e0cd))
* **bot:** release-please ([#9](https://github.com/dhiraj-tapkir/fundlens/issues/9)) ([c81c3b2](https://github.com/dhiraj-tapkir/fundlens/commit/c81c3b281335433ff28b887b3aa5f3b8626416d2))
* **bot:** tag releases as vX.Y.Z ([#11](https://github.com/dhiraj-tapkir/fundlens/issues/11)) ([87e0b87](https://github.com/dhiraj-tapkir/fundlens/commit/87e0b87c8feaa4349cb79089eaf26499f7c00828))
* **bot:** use client-id for the app token ([#16](https://github.com/dhiraj-tapkir/fundlens/issues/16)) ([7cf8934](https://github.com/dhiraj-tapkir/fundlens/commit/7cf8934e0af15a6b27b2145dea919ee18db536a9))

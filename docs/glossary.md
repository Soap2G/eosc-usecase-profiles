# Glossary

## Terms of this repository

| Term | Meaning |
|---|---|
| Node | An organisation that offers services to the EOSC Federation, for example the CERN Node. |
| Use case | A described piece of research or training work that runs on one or more Nodes. |
| Profile | The YAML file that describes one use case at technology level. |
| Node baseline | The technologies a Node runs, whatever the use case (`node.yaml`). |
| Technology | A concrete piece of infrastructure, such as REANA or XRootD, listed in `vocab/technologies.yaml`. A technology is not an end-user application. |
| Cross-Node pattern | A way in which a use case touches other Nodes (P1 to P7), for example "compute-to-data". |
| Requirement | A capability that a partner Node must offer so that a use case can run there (R01 to R18). |
| `D` / `V` | D: the use case text or the public catalogue states it. V: expected, to verify with the coordinator. |
| `now` / `later` | `now`: the use case does it, or plans it as described. `later`: a stated future or potential step. Only `now` is counted. |
| Gap | Something that the use case text does not say, and that the interoperability profile needs. |
| Interoperability profile | The minimum set of capabilities that all Nodes agree to offer. The WG derives it from the requirements. |

## Technical terms

| Term | Meaning |
|---|---|
| AAI | Authentication and Authorisation Infrastructure. It lets a user log in once and use services at many Nodes. |
| OIDC | OpenID Connect. The standard that most AAI services use for login and tokens. |
| JWT / access token | A signed token that proves who the user is and what the user may do. |
| IAM proxy | A service that accepts identities from many providers and issues its own tokens. |
| REANA | A platform that runs containerised, declarative analysis workflows and records their provenance. |
| Snakemake, CWL, Yadage | Languages to describe workflows. |
| OCI container | A software package in the open container format. Docker images are OCI images. |
| Apptainer, Podman | Tools that run containers without root rights ("rootless"). |
| Kubernetes | A system that runs and manages containers on a cluster. |
| HTCondor, Slurm | Batch systems that queue and run jobs on a compute cluster. |
| GA4GH TES / WES | Standard interfaces to submit a task (TES) or a workflow (WES) to a compute service. |
| CVMFS | CernVM File System. A read-only, cached file system that delivers experiment software to worker nodes. |
| EOS | The CERN disk storage system. |
| XRootD | A protocol to read data from HEP storage, also by streaming. |
| WebDAV, HTTP-TPC | WebDAV: data access over HTTPS. HTTP-TPC: third-party copy, where two storage systems transfer a file directly and the client only starts it. |
| S3 | A common API for object storage. |
| Rucio | A system that places and replicates data across storage sites under rules. |
| RSE | Rucio Storage Element. A storage endpoint that Rucio manages. |
| FTS | File Transfer Service. It runs the transfers that Rucio requests. |
| Provenance | The record of the inputs, steps, software and outputs of a run. |
| RO-Crate | A format that packages data and metadata about a research object. |
| Compute-to-data | Send the computation to the Node that holds the data, and not the reverse. |
| Gravity | The EOSC project that collects and validates the Node use cases. |
| WG | Working group. Here: the EOSC Federated Storage and Compute WG. |

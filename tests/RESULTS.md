# Test results for the revised Refinery model

Each `.problem` file below was opened in Refinery with the revised metamodel.
The table lists the errors we expect and whether Refinery reported exactly these errors.

Model version (commit): `PUT-COMMIT-HASH-HERE`
Date of the runs: `PUT-DATE-HERE`

| File | What it tests | Expected errors | Result |
|---|---|---|---|
| `tpcc_full_model.problem` | Complete TPC-C model (running example) | none | to check |
| `fig5_a_unrealized_intent.problem` | Figure 5(a), Violation 1 | `unrealizedIntent(AuditSharing)` | OK |
| `fig5_b_policy_infeasibility.problem` | Figure 5(b), Violation 2 | `majorityPolicyNotSatisfied(CC_Item)` | OK |
| `fig5_c_single_org_channel.problem` | Figure 5(c), Violation 3, multi-organization requirement declared | `singleOrgChannel(ChPrivate)` | OK |
| `fig5_c2_single_org_channel_not_required.problem` | Same channel as (c), requirement not declared | none | to check |
| `fig5_d_participation_mismatch.problem` | Figure 5(d), Violation 4 | `unintendedParticipant(ChNewOrders, Courier)` | OK |
| `fig5_e_cross_channel_endorsement.problem` | Figure 5(e), Violation 5 | `crossChannelEndorsement(EndorserCour, CC_NewOrder)` | OK |
| `smallest_example_1_fabric_only.problem` | Section VII-B example, governance requirement not declared | none | OK |
| `smallest_example_2_with_governance.problem` | Section VII-B example, MultiOrgApprovalRequirement declared | `singleOrgApproval(CC_NewOrder)` | OK |

"OK" means Refinery reported exactly the expected errors and no others.

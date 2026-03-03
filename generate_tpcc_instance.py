/*
 * Copyright (c) 2026-present Contributors to the A Four-Layer Modeling 
 * Framework for Policy-Driven Design in Hyperledger Fabric project.
 *
 * This program and the accompanying materials are made available under the
 * terms of the Eclipse Public License 2.0 which is available at
 * https://www.eclipse.org/legal/epl-2.0/.
 *
 * SPDX-License-Identifier: EPL-2.0
 */

# Copyright (c) 2026 Contributors to the HLF-Layered-Modeling Project.
# Licensed under the MIT License. See LICENSE file in the project root for full license information.
#!/usr/bin/env python3
"""
Generate scaled TPC-C-like Hyperledger Fabric instance models.

Scaling dimensions:
  - Organizations: multiply each role (Manufacturer, Distributor, etc.)
  - Nodes per org: orderers and endorsers
  - Hosts per org: infrastructure redundancy
  - Network topology: flat (single network) or hub (per-org + central hub)

Usage:
  python generate_tpcc_instance.py --scale 10 --output tpcc-scale-10.problem
  python generate_tpcc_instance.py --manufacturers 5 --retailers 20 --nodes-per-org 3
  python generate_tpcc_instance.py --scale 100 --hub-network --hosts-per-org 2
"""

import argparse
from dataclasses import dataclass
from typing import List, TextIO
import sys


@dataclass
class ScalingParams:
    num_manufacturers: int = 1
    num_distributors: int = 1
    num_retailers: int = 1
    num_couriers: int = 1
    num_regulators: int = 1
    nodes_per_org: int = 1
    hosts_per_org: int = 1
    use_hub_network: bool = True


# Channel participation by role
ROLE_CHANNELS = {
    "Manufacturer": ["ChCommon", "ChInventory", "ChNewOrders"],
    "Distributor": ["ChCommon", "ChInventory", "ChNewOrders"],
    "Retailer": ["ChCommon", "ChInventory", "ChNewOrders", "ChCustomer"],
    "Courier": ["ChCommon", "ChCustomer"],
    "Regulator": ["ChCommon", "ChInventory"],
}

# Chaincode-to-channel mapping
CHANNEL_CHAINCODES = {
    "ChCommon": ["CC_Warehouse", "CC_District"],
    "ChInventory": ["CC_Item", "CC_Stock", "CC_Order", "CC_OrderLine"],
    "ChNewOrders": ["CC_NewOrder"],
    "ChCustomer": ["CC_Customer", "CC_Payment"],
}

# Chaincode policies
CHAINCODE_POLICIES = {
    "CC_Warehouse": "PolicyAll",
    "CC_District": "PolicyAll",
    "CC_Item": "PolicyMajority",
    "CC_Stock": "PolicyMajority",
    "CC_Order": "PolicyMajority",
    "CC_OrderLine": "PolicyMajority",
    "CC_NewOrder": "PolicyMajority",
    "CC_Customer": "PolicyAll",
    "CC_Payment": "PolicyAll",
}

CHANNELS = ["ChCommon", "ChInventory", "ChNewOrders", "ChCustomer"]
CHAINCODES = list(CHAINCODE_POLICIES.keys())

# Intent-to-channel mapping
INTENT_CHANNEL = {
    "ReferenceDataSharing": "ChCommon",
    "InventoryTracking": "ChInventory",
    "OrderProcessing": "ChNewOrders",
    "CustomerFulfillment": "ChCustomer",
}

# Intent participants by role
INTENT_ROLES = {
    "ReferenceDataSharing": ["Manufacturer", "Distributor", "Retailer", "Courier", "Regulator"],
    "InventoryTracking": ["Manufacturer", "Distributor", "Retailer", "Regulator"],
    "OrderProcessing": ["Manufacturer", "Distributor", "Retailer"],
    "CustomerFulfillment": ["Retailer", "Courier"],
}


def generate_orgs(params: ScalingParams) -> List[tuple]:
    """Generate list of (org_name, role) tuples."""
    orgs = []
    for i in range(params.num_manufacturers):
        orgs.append((f"Manufacturer_{i+1}" if params.num_manufacturers > 1 else "Manufacturer", "Manufacturer"))
    for i in range(params.num_distributors):
        orgs.append((f"Distributor_{i+1}" if params.num_distributors > 1 else "Distributor", "Distributor"))
    for i in range(params.num_retailers):
        orgs.append((f"Retailer_{i+1}" if params.num_retailers > 1 else "Retailer", "Retailer"))
    for i in range(params.num_couriers):
        orgs.append((f"Courier_{i+1}" if params.num_couriers > 1 else "Courier", "Courier"))
    for i in range(params.num_regulators):
        orgs.append((f"Regulator_{i+1}" if params.num_regulators > 1 else "Regulator", "Regulator"))
    return orgs


def write_header(f: TextIO, params: ScalingParams, orgs: List[tuple]):
    """Write file header with statistics."""
    total_orgs = len(orgs)
    total_nodes = total_orgs * params.nodes_per_org * 2  # orderers + endorsers
    total_hosts = total_orgs * params.hosts_per_org
    total_networks = (total_orgs + 1) if params.use_hub_network else 1
    total_interconnects = total_orgs if params.use_hub_network else 0
    
    f.write(f"""// ============================================================================
// TPC-C Scaled Instance Model (Auto-Generated)
// ============================================================================
//
// Scaling parameters:
//   Manufacturers: {params.num_manufacturers}
//   Distributors:  {params.num_distributors}
//   Retailers:     {params.num_retailers}
//   Couriers:      {params.num_couriers}
//   Regulators:    {params.num_regulators}
//   Nodes per org: {params.nodes_per_org}
//   Hosts per org: {params.hosts_per_org}
//   Network topology: {"hub" if params.use_hub_network else "flat"}
//
// Instance statistics:
//   Organizations:          {total_orgs}
//   Channels:               {len(CHANNELS)}
//   Chaincodes:             {len(CHAINCODES)}
//   Orderers:               {total_orgs * params.nodes_per_org}
//   Endorsers:              {total_orgs * params.nodes_per_org}
//   Hosts:                  {total_hosts}
//   Networks:               {total_networks}
//   Network interconnects:  {total_interconnects}
//
// ============================================================================

""")


def write_layer0(f: TextIO, params: ScalingParams, orgs: List[tuple]):
    """Write Layer 0: Consortium Structure."""
    f.write("""// ============================================================================
// LAYER 0: CONSORTIUM STRUCTURE
// ============================================================================

Consortium(SupplyChainConsortium).

// Organizations
""")
    
    # Organizations
    for org_name, _ in orgs:
        f.write(f"Organization({org_name}).\n")
    f.write("\n")
    
    for org_name, _ in orgs:
        f.write(f"members(SupplyChainConsortium, {org_name}).\n")
    f.write("\n")
    
    # Collaboration Intents
    f.write("// Collaboration Intents\n")
    for intent in INTENT_CHANNEL.keys():
        f.write(f"CollaborationIntent({intent}).\n")
    f.write("\n")
    
    for intent in INTENT_CHANNEL.keys():
        f.write(f"intents(SupplyChainConsortium, {intent}).\n")
    f.write("\n")
    
    # Intent participants
    f.write("// Intent participants\n")
    for intent, roles in INTENT_ROLES.items():
        for org_name, role in orgs:
            if role in roles:
                f.write(f"participants({intent}, {org_name}).\n")
        f.write("\n")


def write_layer1(f: TextIO):
    """Write Layer 1: Network Architecture."""
    f.write("""// ============================================================================
// LAYER 1: NETWORK ARCHITECTURE
// ============================================================================

// Channels
""")
    
    for channel in CHANNELS:
        f.write(f"Channel({channel}).\n")
    f.write("\n")
    
    for channel in CHANNELS:
        f.write(f"channels(SupplyChainConsortium, {channel}).\n")
    f.write("\n")
    
    # Realization links
    f.write("// Intent realization\n")
    for intent, channel in INTENT_CHANNEL.items():
        f.write(f"realizedBy({intent}, {channel}).\n")
    f.write("\n")
    
    # Policies
    f.write("// Policies\n")
    f.write("AllPolicy(PolicyAll).\n")
    f.write("MajorityPolicy(PolicyMajority).\n\n")
    
    # Chaincodes
    f.write("// Chaincodes\n")
    for chaincode in CHAINCODES:
        f.write(f"ChaincodeInstance({chaincode}).\n")
    f.write("\n")
    
    for channel, ccs in CHANNEL_CHAINCODES.items():
        for cc in ccs:
            f.write(f"chaincodes({channel}, {cc}).\n")
    f.write("\n")
    
    f.write("// Chaincode policies\n")
    for cc, policy in CHAINCODE_POLICIES.items():
        f.write(f"policy({cc}, {policy}).\n")
    f.write("\n")


def write_layer3(f: TextIO, params: ScalingParams, orgs: List[tuple]):
    """Write Layer 3: Infrastructure (before Layer 2 for deployment refs)."""
    f.write("""// ============================================================================
// LAYER 3: INFRASTRUCTURE
// ============================================================================

// Communication networks
""")
    
    if params.use_hub_network:
        f.write("CommunicationNetwork(HubNetwork).\n")
        f.write("networks(SupplyChainConsortium, HubNetwork).\n")
        for org_name, _ in orgs:
            f.write(f"CommunicationNetwork(Net_{org_name}).\n")
        f.write("\n")
        for org_name, _ in orgs:
            f.write(f"networks(SupplyChainConsortium, Net_{org_name}).\n")
        f.write("\n")
        
        # Network interconnections
        f.write("// Network interconnections (hub topology)\n")
        for i, (org_name, _) in enumerate(orgs):
            f.write(f"NetworkInterconnection(Link_{org_name}).\n")
        f.write("\n")
        for org_name, _ in orgs:
            f.write(f"links(Link_{org_name}, Net_{org_name}).\n")
            f.write(f"links(Link_{org_name}, HubNetwork).\n")
        f.write("\n")
        for org_name, _ in orgs:
            f.write(f"interconnections(SupplyChainConsortium, Link_{org_name}).\n")
        f.write("\n")
    else:
        f.write("CommunicationNetwork(ConsortiumNetwork).\n")
        f.write("networks(SupplyChainConsortium, ConsortiumNetwork).\n\n")
    
    # Hosts
    f.write("// Hosts\n")
    for org_name, _ in orgs:
        for h in range(params.hosts_per_org):
            host_suffix = f"_{h+1}" if params.hosts_per_org > 1 else ""
            f.write(f"Host(Host_{org_name}{host_suffix}).\n")
    f.write("\n")
    
    for org_name, _ in orgs:
        for h in range(params.hosts_per_org):
            host_suffix = f"_{h+1}" if params.hosts_per_org > 1 else ""
            f.write(f"hosts({org_name}, Host_{org_name}{host_suffix}).\n")
    f.write("\n")
    
    # Host network connections
    f.write("// Host network connections\n")
    for org_name, _ in orgs:
        for h in range(params.hosts_per_org):
            host_suffix = f"_{h+1}" if params.hosts_per_org > 1 else ""
            host_name = f"Host_{org_name}{host_suffix}"
            if params.use_hub_network:
                f.write(f"connectedTo({host_name}, Net_{org_name}).\n")
            else:
                f.write(f"connectedTo({host_name}, ConsortiumNetwork).\n")
    f.write("\n")


def write_layer2(f: TextIO, params: ScalingParams, orgs: List[tuple]):
    """Write Layer 2: Node Topology."""
    f.write("""// ============================================================================
// LAYER 2: NODE TOPOLOGY
// ============================================================================

// Ordering nodes
""")
    
    # Orderers
    for org_name, _ in orgs:
        for n in range(params.nodes_per_org):
            node_suffix = f"_{n+1}" if params.nodes_per_org > 1 else ""
            f.write(f"OrderingNode(Orderer_{org_name}{node_suffix}).\n")
    f.write("\n")
    
    # Orderer deployment
    f.write("// Orderer deployment\n")
    for org_name, _ in orgs:
        for n in range(params.nodes_per_org):
            node_suffix = f"_{n+1}" if params.nodes_per_org > 1 else ""
            # Distribute nodes across hosts round-robin
            host_idx = n % params.hosts_per_org
            host_suffix = f"_{host_idx+1}" if params.hosts_per_org > 1 else ""
            f.write(f"deployedOn(Orderer_{org_name}{node_suffix}, Host_{org_name}{host_suffix}).\n")
    f.write("\n")
    
    # Orderer channel assignments
    f.write("// Orderer channel assignments\n")
    for org_name, role in orgs:
        channels = ROLE_CHANNELS[role]
        for n in range(params.nodes_per_org):
            node_suffix = f"_{n+1}" if params.nodes_per_org > 1 else ""
            for channel in channels:
                f.write(f"orders(Orderer_{org_name}{node_suffix}, {channel}).\n")
    f.write("\n")
    
    # Endorsers
    f.write("// Endorsing nodes\n")
    for org_name, _ in orgs:
        for n in range(params.nodes_per_org):
            node_suffix = f"_{n+1}" if params.nodes_per_org > 1 else ""
            f.write(f"EndorsingNode(Endorser_{org_name}{node_suffix}).\n")
    f.write("\n")
    
    # Endorser deployment
    f.write("// Endorser deployment\n")
    for org_name, _ in orgs:
        for n in range(params.nodes_per_org):
            node_suffix = f"_{n+1}" if params.nodes_per_org > 1 else ""
            host_idx = n % params.hosts_per_org
            host_suffix = f"_{host_idx+1}" if params.hosts_per_org > 1 else ""
            f.write(f"deployedOn(Endorser_{org_name}{node_suffix}, Host_{org_name}{host_suffix}).\n")
    f.write("\n")
    
    # Endorser chaincode assignments
    f.write("// Endorser chaincode assignments\n")
    for org_name, role in orgs:
        channels = ROLE_CHANNELS[role]
        chaincodes = []
        for ch in channels:
            chaincodes.extend(CHANNEL_CHAINCODES[ch])
        for n in range(params.nodes_per_org):
            node_suffix = f"_{n+1}" if params.nodes_per_org > 1 else ""
            for cc in chaincodes:
                f.write(f"endorses(Endorser_{org_name}{node_suffix}, {cc}).\n")
    f.write("\n")


def write_scope(f: TextIO, params: ScalingParams, orgs: List[tuple]):
    """Write scope declaration."""
    total_orgs = len(orgs)
    total_orderers = total_orgs * params.nodes_per_org
    total_endorsers = total_orgs * params.nodes_per_org
    total_hosts = total_orgs * params.hosts_per_org
    total_networks = (total_orgs + 1) if params.use_hub_network else 1
    total_interconnects = total_orgs if params.use_hub_network else 0
    
    f.write(f"""// ============================================================================
// SCOPE
// ============================================================================

scope
    Consortium = 1,
    Organization = {total_orgs},
    CollaborationIntent = {len(INTENT_CHANNEL)},
    Channel = {len(CHANNELS)},
    ChaincodeInstance = {len(CHAINCODES)},
    Policy = 2,
    Node = {total_orderers + total_endorsers},
    OrderingNode = {total_orderers},
    EndorsingNode = {total_endorsers},
    Host = {total_hosts},
    CommunicationNetwork = {total_networks},
    NetworkInterconnection = {total_interconnects}.
""")


def generate_instance(params: ScalingParams, output: TextIO):
    """Generate complete instance model."""
    orgs = generate_orgs(params)
    
    write_header(output, params, orgs)
    write_layer0(output, params, orgs)
    write_layer1(output)
    write_layer3(output, params, orgs)  # Before Layer 2 for deployment refs
    write_layer2(output, params, orgs)
    write_scope(output, params, orgs)


def main():
    parser = argparse.ArgumentParser(
        description="Generate scaled TPC-C Hyperledger Fabric instance models"
    )
    
    # Convenience scaling
    parser.add_argument(
        "--scale", type=int, default=None,
        help="Uniform scale factor for all organization roles"
    )
    
    # Fine-grained organization counts
    parser.add_argument("--manufacturers", type=int, default=1)
    parser.add_argument("--distributors", type=int, default=1)
    parser.add_argument("--retailers", type=int, default=1)
    parser.add_argument("--couriers", type=int, default=1)
    parser.add_argument("--regulators", type=int, default=1)
    
    # Node and host scaling
    parser.add_argument(
        "--nodes-per-org", type=int, default=1,
        help="Number of orderers and endorsers per organization"
    )
    parser.add_argument(
        "--hosts-per-org", type=int, default=1,
        help="Number of hosts per organization"
    )
    
    # Network topology
    parser.add_argument(
        "--hub-network", action="store_true", default=True,
        help="Use hub network topology (per-org networks + central hub)"
    )
    parser.add_argument(
        "--flat-network", action="store_true",
        help="Use flat network topology (single shared network)"
    )
    
    # Output
    parser.add_argument(
        "--output", "-o", type=str, default=None,
        help="Output file (default: stdout)"
    )
    
    args = parser.parse_args()
    
    # Build params
    params = ScalingParams(
        num_manufacturers=args.scale or args.manufacturers,
        num_distributors=args.scale or args.distributors,
        num_retailers=args.scale or args.retailers,
        num_couriers=args.scale or args.couriers,
        num_regulators=args.scale or args.regulators,
        nodes_per_org=args.nodes_per_org,
        hosts_per_org=args.hosts_per_org,
        use_hub_network=not args.flat_network,
    )
    
    # Generate
    if args.output:
        with open(args.output, "w") as f:
            generate_instance(params, f)
        print(f"Generated: {args.output}", file=sys.stderr)
        
        # Print statistics
        orgs = generate_orgs(params)
        total_orgs = len(orgs)
        print(f"  Organizations: {total_orgs}", file=sys.stderr)
        print(f"  Orderers: {total_orgs * params.nodes_per_org}", file=sys.stderr)
        print(f"  Endorsers: {total_orgs * params.nodes_per_org}", file=sys.stderr)
        print(f"  Hosts: {total_orgs * params.hosts_per_org}", file=sys.stderr)
    else:
        generate_instance(params, sys.stdout)


if __name__ == "__main__":
    main()

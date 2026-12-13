# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Offline unit tests for 5GC user-plane payload helpers (ping, iperf3, python-tcp)."""
import json
from pathlib import Path
import socket
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import payload


class PayloadParsingTests(unittest.TestCase):
    def test_parse_ue_tun_extracts_ifname_and_ipv4(self):
        log = (
            "[NAS] Received PDU Session Establishment Accept, UE IPv4: 10.45.1.2\n"
            "[OIP] TUN Interface oaitun_ue1 successfully configured, IPv4 10.45.1.2, IPv6 (null)\n"
        )
        self.assertEqual(payload.parse_ue_tun(log), ("oaitun_ue1", "10.45.1.2"))
        self.assertIsNone(payload.parse_ue_tun("no tunnel yet"))

    def test_peer_ip_uses_same_subnet_gateway(self):
        self.assertEqual(payload.peer_ip("10.45.1.2"), "10.45.1.1")
        self.assertEqual(payload.peer_ip("10.45.0.7"), "10.45.0.1")
        with self.assertRaises(ValueError):
            payload.peer_ip("not-an-ip")

    def test_parse_ping_success_and_loss(self):
        ok_out = (
            "PING 10.45.1.1 (10.45.1.1) from 10.45.1.2 oaitun_ue1: 56(84) bytes of data.\n"
            "3 packets transmitted, 3 received, 0% packet loss, time 405ms\n"
            "rtt min/avg/max/mdev = 14.400/16.000/18.100/1.500 ms\n"
        )
        res = payload.parse_ping(ok_out)
        self.assertTrue(res["ok"])
        self.assertEqual(res["received"], 3)
        self.assertEqual(res["rtt_ms"]["avg"], 16.0)

        loss_out = "3 packets transmitted, 1 received, 66.6667% packet loss, time 2000ms\n"
        res_loss = payload.parse_ping(loss_out)
        self.assertFalse(res_loss["ok"])
        self.assertEqual(res_loss["received"], 1)

    def test_parse_iperf3_json(self):
        sample = json.dumps({
            "end": {
                "sum_sent": {"bytes": 1500000, "bits_per_second": 4000000.0},
                "sum_received": {"bytes": 1250000, "bits_per_second": 3333333.3},
            }
        })
        nbytes, mbps = payload.parse_iperf3(sample)
        self.assertEqual(nbytes, 1250000)
        self.assertEqual(mbps, 3.333)

    def test_format_summary(self):
        res = {
            "ping": {"ok": True, "transmitted": 3, "received": 3, "rtt_ms": {"avg": 15.2}},
            "throughput": {"ok": True, "tool": "iperf3", "ul_mbps": 12.5, "dl_mbps": 28.4},
        }
        self.assertEqual(
            payload.format_summary(res),
            "ping 3/3 15.2ms, iperf3 UL 12.50 / DL 28.40 Mbps",
        )

    def test_harq_stats_clean_and_failures(self):
        clean_gnb = (
            "2026-12-13 [PHY     ] [I] [10.0] PUSCH: rnti=0x4601 tbs=544 crc=OK ack=1 sinr=40dB\n"
            "2026-12-13 [RLC     ] [I] du=0 ue=0 SRB1 UL: RX status PDU. id=0 ack_sn=1 n_nack=0\n"
        )
        clean_ue = (
            "    DL harq: 4202/0 avg code rate 0.9\n"
            "    UL harq: 1323/0 avg code rate 0.9\n"
        )
        ok_stats = payload.harq_stats(clean_gnb, clean_ue)
        self.assertTrue(ok_stats["ok"])
        self.assertEqual(ok_stats["failures"], 0)

        bad_gnb = (
            "2026-12-13 [PHY     ] [I] [10.0] PUSCH: rnti=0x4601 tbs=9222 crc=KO ack=1 sinr=-22dB\n"
            "2026-12-13 [PHY     ] [I] [10.1] PUCCH: rnti=0x4601 ack=10 sinr=40dB\n"
            "2026-12-13 [SCHED   ] [I] [10.2] rnti=0x4601 h_id=0: Discarding UL HARQ process TB\n"
        )
        bad_ue = (
            "    DL harq: 2017/258/161/73/42 avg code rate 0.0\n"
            "    UL harq: 628/57/15/9/4 avg code rate 0.9\n"
        )
        bad_stats = payload.harq_stats(bad_gnb, bad_ue)
        self.assertFalse(bad_stats["ok"])
        self.assertEqual(bad_stats["ul_crc_ko"], 1)
        self.assertEqual(bad_stats["dl_nacks"], 1)
        self.assertEqual(bad_stats["harq_discards"], 1)
        self.assertEqual(bad_stats["ue_dl_retx"], 258 + 161 + 73 + 42)
        self.assertEqual(bad_stats["ue_ul_retx"], 57 + 15 + 9 + 4)
        summary = payload.format_harq_failures(bad_stats)
        self.assertIn("PUSCH crc=KO=1", summary)
        self.assertIn("DL NACK=1", summary)
        self.assertIn("UE DL retx=534", summary)

    def test_harq_stats_cg_transition_dtx_vs_real_failures(self):
        clean_ue = "    DL harq: 500/0 avg code rate 0.9\n    UL harq: 500/0 avg code rate 0.9\n"
        # Type 1 CG pre-reconf-complete DTX and post-release DTX are exempted when active CG decoded cleanly.
        cg_transition = (
            "2026-12-13 [SCHED   ] [I] [188.17] Slot decisions pci=1: UL: ue=0 rnti=0x4602 h_id=1 ss_id=0 rb=[12..18) newtx=true rv=0 tbs=133 k2=0\n"
            "2026-12-13 [PHY     ] [I] [188.17] PUSCH: rnti=0x4602 harq_id=1 tbs=133 crc=KO iter=6.0 sinr=infdB\n"
            "2026-12-13 [PHY     ] [I] [189.7] PUSCH: rnti=0x4602 harq_id=2 tbs=133 crc=OK iter=1.0 sinr=44.4dB\n"
            "2026-12-13 [RRC     ] [I] ue=0 c-rnti=0x4601: DCCH UL rrcReconfigurationComplete\n"
            "2026-12-13 [RRC     ] [I] ue=0 c-rnti=0x4601: DCCH DL rrcRelease\n"
            "2026-12-13 [PHY     ] [I] [1.7] PUSCH: rnti=0x4602 harq_id=2 tbs=133 crc=KO iter=6.0 sinr=infdB\n"
        )
        ok = payload.harq_stats(cg_transition, clean_ue)
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["ul_crc_ko"], 0)

        # Active-window CG crc=KO, finite-SINR CG crc=KO, or dynamic PUSCH crc=KO must still fail.
        cg_active_ko = (
            "2026-12-13 [SCHED   ] [I] [188.17] Slot decisions pci=1: UL: ue=0 rnti=0x4602 h_id=1 ss_id=0 rb=[12..18) newtx=true rv=0 tbs=133 k2=0\n"
            "2026-12-13 [PHY     ] [I] [189.7] PUSCH: rnti=0x4602 harq_id=2 tbs=133 crc=OK iter=1.0 sinr=44.4dB\n"
            "2026-12-13 [RRC     ] [I] ue=0 c-rnti=0x4601: DCCH UL rrcReconfigurationComplete\n"
            "2026-12-13 [PHY     ] [I] [200.7] PUSCH: rnti=0x4602 harq_id=3 tbs=133 crc=KO iter=6.0 sinr=infdB\n"
            "2026-12-13 [PHY     ] [I] [200.17] PUSCH: rnti=0x4601 harq_id=0 tbs=200 crc=KO iter=6.0 sinr=infdB\n"
            "2026-12-13 [RRC     ] [I] ue=0 c-rnti=0x4601: DCCH DL rrcRelease\n"
        )
        bad = payload.harq_stats(cg_active_ko, clean_ue)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["ul_crc_ko"], 2)


class PythonTcpLoopbackTests(unittest.TestCase):
    def test_bidirectional_python_tcp_over_loopback(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        with subprocess.Popen(
            [sys.executable, "-c", payload._PY_SERVER_SCRIPT, "127.0.0.1", str(port), "0.15"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        ) as srv:
            self.assertEqual(srv.stdout.readline().strip(), "READY")
            res = payload.run_python_tcp_client("127.0.0.1", "127.0.0.1", None, 0.15, port)
            self.assertTrue(res["ok"])
            self.assertEqual(res["tool"], "python-tcp")
            self.assertGreater(res["ul_bytes"], 0)
            self.assertGreater(res["dl_bytes"], 0)
            self.assertGreater(res["ul_mbps"], 0.0)
            self.assertGreater(res["dl_mbps"], 0.0)
            srv.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()

"""Database initialization and realistic seed data generation for ARCHIVE // 09."""
import os
import sqlite3
from werkzeug.security import generate_password_hash


def init_database(db_path=None):
    """Initialize database tables and seed realistic operational records."""
    if db_path is None:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        db_path = os.path.join(base_dir, 'data', 'archive.db')

    # Ensure data directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Load and execute schema
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r', encoding='utf-8') as f:
        cursor.executescript(f.read())

    # Seed users if not present
    cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'archivist'")
    if cursor.fetchone()[0] == 0:
        analyst_password_hash = generate_password_hash('archive2026')
        admin_password_hash = generate_password_hash('svc_sysadmin_offline_key_disabled')
        users_data = [
            ('archivist', analyst_password_hash, 'analyst'),
            ('sysadmin', admin_password_hash, 'administrator')
        ]
        cursor.executemany(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            users_data
        )

    # Seed records if empty
    cursor.execute("SELECT COUNT(*) FROM records")
    if cursor.fetchone()[0] == 0:
        records_data = [
            # TELEMETRY
            ('REC-0101', 'Primary Cooling Loop Thermal Gradient Scan', 'TELEMETRY', 'ACTIVE', '2023-01-14 08:30:12'),
            ('REC-0104', 'Reactor Core Flux Distribution Sensor Feed', 'TELEMETRY', 'ACTIVE', '2023-02-02 11:15:00'),
            ('REC-0107', 'Secondary Reactor Coolant Flow Rate Metrics', 'TELEMETRY', 'ACTIVE', '2023-02-20 16:40:00'),
            ('REC-0109', 'Reactor Pressure Vessel Temperature Gradient Feed', 'TELEMETRY', 'ACTIVE', '2023-03-01 08:12:30'),
            ('REC-0112', 'Secondary Coolant Pressurizer Differential Log', 'TELEMETRY', 'ACTIVE', '2023-03-19 14:22:45'),
            ('REC-0118', 'Atmospheric Pressure Variance - Sub-Basement B', 'TELEMETRY', 'ACTIVE', '2023-04-05 09:04:18'),
            ('REC-0125', 'High-Voltage Bus Bar Current Log - Grid 4', 'TELEMETRY', 'ACTIVE', '2023-05-11 16:48:30'),
            ('REC-0133', 'Auxiliary Generator Fuel Consumption Telemetry', 'TELEMETRY', 'ACTIVE', '2023-06-22 03:10:05'),
            ('REC-0135', 'Auxiliary Backup Generator Fuel System Pressure Test', 'TELEMETRY', 'ACTIVE', '2023-06-25 14:10:00'),
            ('REC-0141', 'Chilled Water Circulation Velocity Metrics', 'TELEMETRY', 'ACTIVE', '2023-07-09 13:55:40'),
            ('REC-0150', 'Seismic Vibration Accelerometer Baseline Log', 'TELEMETRY', 'ACTIVE', '2023-08-17 18:02:11'),
            ('REC-0158', 'Transformer Oil Temperature Drift - Substation 2', 'TELEMETRY', 'ACTIVE', '2023-09-30 07:44:50'),
            ('REC-0164', 'Exhaust Stack Emission Opacity Continuous Reading', 'TELEMETRY', 'ACTIVE', '2023-11-12 21:30:00'),

            # SECURITY_AUDIT
            ('REC-0202', 'Physical Security Keycard Terminal 7 Access Log', 'SECURITY_AUDIT', 'ACTIVE', '2023-01-20 07:11:04'),
            ('REC-0209', 'Perimeter Security IR Motion Detector Ping Analysis', 'SECURITY_AUDIT', 'ACTIVE', '2023-02-18 23:40:15'),
            ('REC-0215', 'Vault Door Hydraulic Locking Security Audit', 'SECURITY_AUDIT', 'ACTIVE', '2023-03-27 15:10:33'),
            ('REC-0221', 'Biometric Security Scanner Firmware Hash Verification', 'SECURITY_AUDIT', 'ACTIVE', '2023-04-14 10:05:59'),
            ('REC-0230', 'Server Rack 12 Tamper Switch Notification', 'SECURITY_AUDIT', 'ACTIVE', '2023-05-29 17:33:21'),
            ('REC-0238', 'Control Room Console Lockout Timeout Audit', 'SECURITY_AUDIT', 'ACTIVE', '2023-07-04 12:18:42'),
            ('REC-0245', 'External Fence Line Fiber-Optic Sensor Integrity', 'SECURITY_AUDIT', 'ACTIVE', '2023-08-23 04:50:19'),
            ('REC-0252', 'Badge Terminal 04 Unauthorized Swipe Exception', 'SECURITY_AUDIT', 'ACTIVE', '2023-10-15 01:29:08'),
            ('REC-0260', 'CCTV DVR Cluster Time Drift Reconciliation', 'SECURITY_AUDIT', 'ACTIVE', '2023-12-01 19:42:36'),

            # FACILITY_OPS
            ('REC-0305', 'HVAC Blower Motor 3 Vibration Spectrum Report', 'FACILITY_OPS', 'ACTIVE', '2023-01-28 09:15:20'),
            ('REC-0312', 'Waste Water Neutralization Valve Calibration', 'FACILITY_OPS', 'ACTIVE', '2023-03-05 14:02:11'),
            ('REC-0318', 'Nitrogen Purge Line Pressure Test - Sector 2', 'FACILITY_OPS', 'ACTIVE', '2023-04-20 11:33:45'),
            ('REC-0329', 'Emergency Lighting Battery Backup Discharge Cycle', 'FACILITY_OPS', 'ACTIVE', '2023-06-14 08:20:00'),
            ('REC-0340', 'Fire Suppression Halon Cylinder Weight Audit', 'FACILITY_OPS', 'ACTIVE', '2023-07-28 16:45:10'),
            ('REC-0348', 'Potable Water Filtration Filter Differential Head', 'FACILITY_OPS', 'ACTIVE', '2023-09-08 10:12:30'),
            ('REC-0355', 'Compressed Air Header Pressure Fluctuation Log', 'FACILITY_OPS', 'ACTIVE', '2023-10-22 13:58:04'),
            ('REC-0362', 'Steam Relief Valve Hydrostatic Reseat Confirmation', 'FACILITY_OPS', 'ACTIVE', '2023-11-30 15:21:40'),

            # NETWORK_LOGS
            ('REC-0402', 'Core Network Subnet 10.40.2.0/24 ARP Table Snapshot', 'NETWORK_LOGS', 'ACTIVE', '2023-02-08 06:00:10'),
            ('REC-0411', 'Optical Network Switch 4 Transceiver Loss Diagnostics', 'NETWORK_LOGS', 'ACTIVE', '2023-03-12 18:41:25'),
            ('REC-0419', 'NTP Synchronization Drift Report - Local Clock 08', 'NETWORK_LOGS', 'ACTIVE', '2023-05-03 04:19:00'),
            ('REC-0420', 'Internal Backbone Network Latency Variance Log', 'NETWORK_LOGS', 'ACTIVE', '2023-05-10 11:14:00'),
            ('REC-0422', 'Offsite Data Center Tape Backup Archive Manifest', 'NETWORK_LOGS', 'ACTIVE', '2023-05-18 19:30:00'),
            ('REC-0428', 'Internal Network Syslog Forwarder Buffer High-Water Mark', 'NETWORK_LOGS', 'ACTIVE', '2023-06-19 22:15:33'),
            ('REC-0435', 'SCADA Network Gateway Protocol Bridge CRC Frame Check', 'NETWORK_LOGS', 'ACTIVE', '2023-08-01 11:08:44'),
            ('REC-0442', 'Core Router BGP Route Flap Damping Thresholds', 'NETWORK_LOGS', 'ACTIVE', '2023-09-14 17:34:52'),
            ('REC-0450', 'Encrypted Trunk Multiplexer Channel Synchronization', 'NETWORK_LOGS', 'ACTIVE', '2023-11-04 08:52:19'),

            # PERSONNEL
            ('REC-0501', 'Shift Handover Log - Watch Team Alpha', 'PERSONNEL', 'ACTIVE', '2023-01-01 06:00:00'),
            ('REC-0508', 'Radiation Dosimeter Monthly Cumulative Readings', 'PERSONNEL', 'ACTIVE', '2023-02-28 17:00:00'),
            ('REC-0514', 'Contractor Security Clearance Renewal - Team 9', 'PERSONNEL', 'ACTIVE', '2023-04-10 13:20:15'),
            ('REC-0522', 'Night Watch Roster Verification - Substation East', 'PERSONNEL', 'ACTIVE', '2023-06-02 23:59:00'),
            ('REC-0530', 'Hazardous Material Handling Annual Qualification Log', 'PERSONNEL', 'ACTIVE', '2023-08-11 15:40:00'),
            ('REC-0539', 'Control Room Operator Fatigue Index Assessment', 'PERSONNEL', 'ACTIVE', '2023-10-09 09:25:14'),

            # INCIDENT_REPORT (Normal operational incidents)
            ('REC-0604', 'Transformer T-2 Partial Discharge Arc Incident', 'INCIDENT_REPORT', 'ACTIVE', '2023-02-14 14:12:00'),
            ('REC-0612', 'Sump Pump Relay Chatter Trip Event', 'INCIDENT_REPORT', 'ACTIVE', '2023-05-18 03:45:22'),
            ('REC-0620', 'Unscheduled Emergency Diesel Generator Auto-Start', 'INCIDENT_REPORT', 'ACTIVE', '2023-08-09 20:11:39'),
            ('REC-0628', 'Feedwater Valve Actuator Stalling Alarm Report', 'INCIDENT_REPORT', 'ACTIVE', '2023-11-19 12:04:55'),

            # COMMUNICATIONS
            ('REC-0703', 'VHF Dispatch Audio Packet Transmission Check', 'COMMUNICATIONS', 'ACTIVE', '2023-03-01 10:14:00'),
            ('REC-0715', 'Inter-Facility Microwave Link Signal Loss Log', 'COMMUNICATIONS', 'ACTIVE', '2023-06-25 19:30:12'),
            ('REC-0728', 'Secure Teletype Carrier Frequency Modulation Report', 'COMMUNICATIONS', 'ACTIVE', '2023-09-22 05:18:41'),

            # MAINTENANCE
            ('REC-0801', 'Scheduled Maintenance: Chiller Unit 1 Condenser Descaling', 'MAINTENANCE', 'ACTIVE', '2023-02-22 13:00:00'),
            ('REC-0810', 'Preventive Maintenance: Main Breaker Lubrication and Wipe Check', 'MAINTENANCE', 'ACTIVE', '2023-05-07 09:45:00'),
            ('REC-0815', 'Emergency Diesel Generator Annual Preventive Maintenance', 'MAINTENANCE', 'ACTIVE', '2023-06-12 10:20:00'),
            ('REC-0819', 'Routine Maintenance: Hydraulic Elevator Cargo Hoist Wire Inspection', 'MAINTENANCE', 'ACTIVE', '2023-07-16 11:20:00'),
            ('REC-0831', 'Diesel Fuel Storage Day-Tank Preventive Maintenance Audit', 'MAINTENANCE', 'ACTIVE', '2023-10-04 16:35:00'),

            # CRITICAL SPECIAL ARCHIVED RECORD:
            ('REC-0909', '[LEGACY ENTRY - INDEX SUPPRESSED]', 'DECOMMISSIONED', 'ARCHIVED', '2021-09-09 03:14:07')
        ]

        cursor.executemany(
            "INSERT INTO records (id, title, category, status, created_at) VALUES (?, ?, ?, ?, ?)",
            records_data
        )

    # Seed archive table
    cursor.execute("SELECT COUNT(*) FROM archive")
    if cursor.fetchone()[0] == 0:
        archive_data = [
            ('REC-0101', 'STANDARD', '2023-01-15 00:00:00'),
            ('REC-0104', 'CONFIDENTIAL', '2023-02-03 00:00:00'),
            ('REC-0118', 'STANDARD', '2023-04-06 00:00:00'),
            ('REC-0202', 'RESTRICTED', '2023-01-21 00:00:00'),
            ('REC-0215', 'RESTRICTED', '2023-03-28 00:00:00'),
            ('REC-0230', 'SECRET', '2023-05-30 00:00:00'),
            ('REC-0305', 'STANDARD', '2023-01-29 00:00:00'),
            ('REC-0318', 'RESTRICTED', '2023-04-21 00:00:00'),
            ('REC-0402', 'CONFIDENTIAL', '2023-02-09 00:00:00'),
            ('REC-0419', 'STANDARD', '2023-05-04 00:00:00'),
            ('REC-0508', 'CONFIDENTIAL', '2023-03-01 00:00:00'),
            ('REC-0604', 'RESTRICTED', '2023-02-15 00:00:00'),
            ('REC-0612', 'STANDARD', '2023-05-19 00:00:00'),
            ('REC-0620', 'RESTRICTED', '2023-08-10 00:00:00'),
            ('REC-0715', 'CONFIDENTIAL', '2023-06-26 00:00:00'),
            ('REC-0801', 'STANDARD', '2023-02-23 00:00:00'),
            ('REC-0810', 'STANDARD', '2023-05-08 00:00:00'),
            # Crucial archive entry for REC-0909:
            ('REC-0909', 'RESTRICTED-ARCHIVE-LEVEL-5', '2021-09-12 11:20:00')
        ]
        cursor.executemany(
            "INSERT INTO archive (record_id, classification, archived_at) VALUES (?, ?, ?)",
            archive_data
        )

    # Seed incident_notes
    cursor.execute("SELECT COUNT(*) FROM incident_notes")
    if cursor.fetchone()[0] == 0:
        notes_data = [
            ('REC-0604', 'Lead Technician M. Gable', 'Arc flash contained within T-2 enclosure. Replacement bushing installed.', '2023-02-14 16:30:00'),
            ('REC-0612', 'Shift Supervisor K. Zhang', 'Relay contacts de-oxidized and chatter suppressed. Drainage cycle normal.', '2023-05-18 06:10:00'),
            ('REC-0620', 'Ops Engineer T. Lindqvist', 'Generator started on false voltage dip. Sensor line grounded and cleared.', '2023-08-09 22:45:00'),
            ('REC-0230', 'Security Analyst R. Vance', 'Rack 12 tamper switch tripped during scheduled cable re-route. Cleared.', '2023-05-29 18:00:00'),
            # Crucial incident notes for REC-0909 with reference ARC-7F19:
            ('REC-0909', 'Chief Archivist V. Vance', 'Incident records expunged per quarantine directive 84. Preserved telemetry snapshot sealed under reference ARC-7F19. Media transferred to cold vault.', '2021-09-09 04:30:12'),
            ('REC-0909', 'Automated Archival Daemon', 'Filing index suppressed from public directory. Cross-reference manifest ARC-7F19 logged.', '2021-09-09 06:00:00')
        ]
        cursor.executemany(
            "INSERT INTO incident_notes (record_id, author, content, created_at) VALUES (?, ?, ?, ?)",
            notes_data
        )

    # Seed system_events (with realistic false leads)
    cursor.execute("SELECT COUNT(*) FROM system_events")
    if cursor.fetchone()[0] == 0:
        events_data = [
            ('BLACKOUT', 'SYS-PWR-04', '2022-04-12 21:04:19', 'Facility Sector 4 total power failure detected. Auxiliary backup generators engaged after 14s delay.'),
            ('AUTH_CHANGE', 'SEC-USR-ROOT', '2022-07-19 03:18:44', 'Emergency administrative privileges temporarily elevated from terminal T-09. Access audit ticket TKT-8841-SEC.'),
            ('DECOMMISSION', 'SRV-BLADE-07', '2022-11-03 16:50:00', 'Decommission protocol completed for auxiliary telemetry blade 07. Cryptographic storage overwrite confirmed.'),
            ('BACKUP', 'TAPE-POOL-B', '2023-01-15 02:00:00', 'Quarterly cold storage differential tape backup verification completed without parity errors.'),
            ('MAINTENANCE', 'HVAC-UNIT-3', '2023-03-22 10:15:30', 'Coolant loop valve seal overhaul and pressure relief diagnostic completed by certified contractor.'),
            ('BLACKOUT', 'GRID-NODE-02', '2023-06-08 14:22:05', 'Transient voltage collapse on East Substation incoming feeder. Circuit breaker trip code 41.'),
            ('AUTH_CHANGE', 'BADGE-TERM-09', '2023-08-14 09:30:11', 'Security guard clearance profile upgraded for perimeter access rotation.'),
            ('DECOMMISSION', 'LEGACY-NODE-03', '2023-10-29 18:02:50', 'Subsystem 03 severed from operational fiber bus. Archival parity check omitted.'),
            ('BACKUP', 'SNAP-VAULT-01', '2023-12-01 01:00:00', 'Annual system configuration snapshot committed to optical disc archive.'),
            ('MAINTENANCE', 'GEN-DIESEL-01', '2024-02-18 11:45:00', 'Emergency generator governor recalibration and load bank stress test passed.')
        ]
        cursor.executemany(
            "INSERT INTO system_events (event_type, reference, timestamp, details) VALUES (?, ?, ?, ?)",
            events_data
        )

    # Seed exports
    cursor.execute("SELECT COUNT(*) FROM exports")
    if cursor.fetchone()[0] == 0:
        exports_data = [
            (
                'ARC-1001',
                'W0VYUE9SVCBMT0cgLy8gQVJDLTEwMDFdClRZUEU6IFJPVVRJTkVfVEVMRU1FVFJZX1NOQVBTSE9UCllTVEVNOiBQUklNQVJZX0NPT0xJTkdfR1JJRApDSEVDS1NVTTogU0hBMjU2OmQ4YjIwOWUxNDRhMmI5MTg3MzE5OWJjNApBbGwgdGVsZW1ldHJ5IGNoYW5uZWxzIHdpdGhpbiBub21pbmFsIG9wZXJhdGlvbmFsIHZhcmlhbmNlLg==',
                '2021-04-10 12:00:00'
            ),
            (
                'ARC-1002',
                'W0VYUE9SVCBMT0cgLy8gQVJDLTEwMDJdClRZUEU6IEZBQ0lMSVRZX0VOVklST05NRU5UQUxfQVVESVQKU1lTVEVNIDogQVRNT1NQSEVSSUNfU0VOU09SU19TVUJfQgpDSEVDS1NVTTogU0hBMjU2OjRhODFiMzdkZjIxOTAxYzkwMDgyZWEKQXRtb3NwaGVyaWMgYmFzZWxpbmUgdmVyaWZpZWQuIE5pdHJvZ2VuIGxpbmUgcHJlc3N1cmUgY29uZmlybWVkIDEyMCBQU0ku',
                '2021-06-15 08:30:00'
            ),
            (
                'ARC-7F19',
                'W0NMQVNTSUZJRUQgSU5DSURFTlQgUkVQT1JUIC8vIEFSQ0hJVkUgRElTUEFUQ0hdCklOQ0lERU5UIElEOiBSRUMtMDkwOQpGQUNJTElUWTogU0VDVE9SLTA5IERFRVAgU1VCLUxFVkVMIFJFU0VBUkNIIFZBVUxUClNFQ1VSSVRZIENMRUFSQU5DRTogTEVWRUwgNSAvIENPTVBBUlRNRU5URUQKQ09OVEFJTk1FTlQgRElSRUNUSVZFOiA4NC1PTUVHQQpEQVRFIE9GIE9DQ1VSUkVOQ0U6IDIwMjEtMDktMDkgMDM6MTQ6MDcgVVRDClNVUEVSVklTT1I6IERSLiBWLiBWQU5DRSAvIENISUVGIEFSQ0hJVklTVAoKSU5DSURFTlQgU1VNTUFSWToKRHVyaW5nIGNvcmUgdGhlcm1hbCBjeWNsZSB0ZXN0aW5nLCBhbiB1bnNjaGVkdWxlZCBwcmVzc3VyaXplciBjb250YWlubWVudCBmYWlsdXJlIHdhcyBkZXRlY3RlZCBpbiBzdWItbGV2ZWwgNC4gQXV0b21hdGVkIHNhZmV0eSBkYW1wZXJzIGZhaWxlZCB0byBzZWF0LCByZXN1bHRpbmcgaW4gbG9jYWxpemVkIGNvbnRhaW5tZW50IHZlbnRpbmcuIFBoeXNpY2FsIGJ1bGtoZWFkcyB3ZXJlIHBlcm1hbmVudGx5IHNlYWxlZCBhdCAwMzoyOCBVVEMuCgpBbGwgcmVsYXRlZCBvcGVyYXRpb25hbCByZWNvcmRzIHdlcmUgcHVyZ2VkIGZyb20gcHJpbWFyeSBpbmRpY2VzIHRvIHByZXZlbnQgdW5hdXRob3JpemVkIGRpc3NlbWluYXRpb24uIFRlbGVtZXRyeSBzbmFwc2hvdCB3YXMgdHJhbnNmZXJyZWQgdG8gc2VhbGVkIGNvbGQgc3RvcmFnZSBtYW5pZmVzdCBBUkMtN0YxOS4KCklOQ0lERU5UIFJFQ09WRVJZIEZMQUc6Ck9XQVNQe3NxbGlfNHJjaDF2M18xbnYzc3QxZzR0MHJfMDkwOV83ZjE5fQoKRElTUEFUQ0ggSEFTSDogOGY5NGUyYjAxYzRhNzYxZTlkMTRmM2MwOWI4MjE5YWU=',
                '2021-09-12 14:05:00'
            ),
            (
                'ARC-8A22',
                'W0VYUE9SVCBMT0cgLy8gQVJDLThBMjJdClRZUEU6IERFQ09NTUlTU0lPTkVEX1NFTlNPUl9MT0cKU1lTVEVNIDogQVVYSUxJQVJZX1NUT1JBR0VfQkxBREVfMDcKQ0hFQ0tTVU06IFNIQTI1Njo3N2YxMDgyZWMxOTk0YTMKQmxhZGUgZGVjb21taXNzaW9uIHByb2NlZHVyZSBjb21wbGV0ZWQuIFBhcml0eSBibG9ja3MgZXJhc2VkLg==',
                '2022-01-20 14:15:00'
            ),
            (
                'ARC-91BD',
                'W0VYUE9SVCBMT0cgLy8gQVJDLTkxQkRdClRZUEU6IEdSSURfVEVMRU1FVFJZX0RJU1BBVENICllTVEVNOiBTVUJTVEFUSU9OX0VBU1RfRkVFREVSCkNIRUNLU1VNOiBTSEEyNTY6OTFiYzAyOTlmNGU4MWEzCkZlZWRlciBidXMgYmFyIHZvbHRhZ2UgcmVndWxhdGlvbiBzdGVhZHkgc3RhdGUgcmVjb3JkZWQgYXQgMTMuOGtWLg==',
                '2022-09-04 19:40:00'
            )
        ]
        cursor.executemany(
            "INSERT INTO exports (reference, payload, created_at) VALUES (?, ?, ?)",
            exports_data
        )

    conn.commit()
    conn.close()
    return True


if __name__ == '__main__':
    print("[*] Initializing ARCHIVE // 09 database...")
    init_database()
    print("[+] Database initialized successfully.")

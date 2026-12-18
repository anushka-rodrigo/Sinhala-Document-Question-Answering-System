import shutil, pathlib
raw = pathlib.Path("data/raw/doc_gather_phase1")
M = {  # new name -> (original name, folder)
 "D01_volleyball_si.pdf": ("වොලිබෝල්.pdf", "accepted"),
 "D02_sigiriya_si.pdf": ("සීගිරිය.pdf", "accepted"),
 "D03_education_sl_si.pdf": ("ශ්_රී_ලංකාවේ_අධ්_යාපනය.pdf", "accepted"),
 "D04_consumer_protection_si.pdf": ("පාරි_භෝගික_ආරක්_ෂණය.pdf", "accepted"),
 "D05_univ_colombo_si.pdf": ("කොළඹ_විශ්වවිද්_යාලය.pdf", "accepted"),
 "D06_law_si.pdf": ("නීතිය.pdf", "accepted"),
 "D07_degree_institutes_si.pdf": ("ශ්_රී_ලංකාවේ_උපාධි_ප්_රධානය_සඳහා_වරලත්_ආයතන_ලැයිස්තුව.pdf", "accepted"),
 "D08_photosynthesis_si.pdf": ("ප්_රභාසංශ්ලේෂණය.pdf", "accepted"),
 "D09_sinharaja_si.pdf": ("සිංහරාජ_වනාන්තරය.pdf", "accepted"),
 "D10_icc_si.pdf": ("ජාත්_යන්තර_ක්_රිකට්_කවුන්සිලය.pdf", "accepted"),
 "D11_anuradhapura_si.pdf": ("අනුරාධපුර_නව_නගරය.pdf", "accepted"),
 "N01_ird_ssl_notice_si.pdf": ("PN_SSL_2022-02_07102022_S.pdf", "noisy"),
 "N02_terminal_benefits_si.pdf": ("Terminal_Benefits_2025_S.pdf", "noisy"),
 "N03_census_summary_si.pdf": ("CPH2024_Exe_Sin.pdf", "noisy"),
 "N04_ird_tpr_guide_si.pdf": ("TPR_Guidelines_1.2_S.pdf", "noisy"),
 "N05_first_instruction_si.pdf": ("First Instruction_ 2025-2026.pdf", "noisy"),
 "N06_appropriation_act_si.pdf": ("03-2025_S_1784552787.pdf", "noisy"),
 "R01_accounting_assets_si.pdf": ("Accounting and Reconciliation of value of non-financial assets of the Government.pdf", "rejected"),
 "R02_letter_nonfinancial_si.pdf": ("Letter-Non-financial Assets Sinhala-20240701.pdf", "rejected"),
 "R03_letter_lands_si.pdf": ("sad-letter-lands-bdgs-20201216-sin.pdf", "rejected"),
 "R04_excess_votes_si.pdf": ("Sad-Excess & Error Votes-20251201.pdf", "rejected"),
 "R05_iit_guide_si.pdf": ("Guide_to_IIT_2526_S.pdf", "rejected"),
 "R06_f1_form_si.pdf": ("F1_Form_S.pdf", "rejected"),
 "R07_dishanathi_si.pdf": ("Dishanathi_Vol1.pdf", "rejected"),
}
for new, (old, folder) in M.items():
    dst = pathlib.Path("data") / folder
    dst.mkdir(parents=True, exist_ok=True)
    src = raw / old
    if src.exists():
        shutil.copy2(src, dst / new)
    else:
        print("MISSING:", old)
print("done")
# Prior TAU R4 exclusion audit, preserved before source-class repair

The prior audit is retained verbatim below. Its original UTF-8 bytes have SHA-256 `7cf1b0ac8e8c31888e2d1de44be6c0fc3d98862a1a611ccdfcee953218b90dcb`. The original draw had 122 exclusions, 50 sampled rows, and two failed rows subsequently fixed. The author repair starts with the 120 residual exclusions and requires a new draw and fresh independent review; no new author repair is relabeled as an old sampled failure.

```json
{
 "school": "tau",
 "drawn_at": "2026-12-04T05:16:05Z",
 "seed": "tau-whole-class-scope-20261204-r4",
 "n": 50,
 "worker": "codex-stage2-20261203",
 "workers": [
  "codex-stage2-20261203"
 ],
 "population": {
  "Alexander M. Bronstein": "c373fcca2295943c",
  "Amir Ban": "07b81a3912b9aa9a",
  "Amir Gilad": "43ebe91b66e12c54",
  "Ankit Gupta": "259faafd4d323316",
  "Asaf Cohen": "f12303bad62dcceb",
  "Asaf Levin": "9bfcb99f9eb399d5",
  "Aviv A. Mezer": "2b2409724e070e29",
  "Aviv Rosenberg": "c745551ecb872631",
  "Bar Alon": "41d0d59efdf60b60",
  "Dan Vilenchik": "c47a76371d0469f8",
  "Dana Cohen Hochberg": "5e67e8ccaf789816",
  "Dana Cohen-Bar": "bf1fd49fd394d3d2",
  "Dana Ron": "1263209eb7767a27",
  "Dani Dorfman": "c156e077ef96b579",
  "Dany Leviatan": "616b4dd6732e37e1",
  "David Burshtein": "185be1e58882ce4d",
  "David Ginat": "a1e3499aed091263",
  "David M. Steinberg": "e52333448c5bff03",
  "Dina Goldin": "63b3d0514841eff0",
  "Dov Te'eni": "1adbba60b4d97cfb",
  "D\u00e1niel Marx": "18524b743f0ee4a2",
  "Edith Cohen": "4766d295e1f66989",
  "Ehud Lehrer": "cc15fb7c89e2bed2",
  "Eliav Buchnik": "7d75075e49984d90",
  "Eran Bamani": "b39779f3fe908cfd",
  "Esther Ezra": "e6a37c1f8af5f6e1",
  "Gali Zimmerman-Moreno": "6602875c8a286dc4",
  "George Weiss": "ac0ec92a10e0e0db",
  "Hadar Cohen Duwek": "703496b4cd0e270c",
  "Ido Cohen": "2de863d7339c3528",
  "Ioana O. Bercea": "7a2b62055264904d",
  "Itay Cohen": "ce9a0a63f6fb42cc",
  "Itzhak Gilboa": "14bd796ad43e954a",
  "Jin Zhang": "9cc869b1eb4f48b5",
  "Julia Kempe": "e242baca817254a7",
  "Karthik C. S.": "77aca61642247d48",
  "Kun Liu": "4390047b03905522",
  "Leah Epstein": "18a278cd2b4db0ff",
  "Lele Wang": "fc4784845e69a145",
  "Liron Cohen": "d203e815f0c8f384",
  "Mor Geva": "cfcc68c09580bb37",
  "Mor Perry": "3ad200f8c2450a60",
  "Nir Shavit": "423ab6b55b2f138f",
  "Oded Regev": "1780ef47a861dca5",
  "Prerona Chatterjee": "37e9f98037d5fdbf",
  "Raid Saabni": "afbc6cb32cecd3cd",
  "Ran Canetti": "f0d287d47ee8193f",
  "Ran Gal": "c65c6015b97ac396",
  "Ronitt Rubinfeld": "7f3c309930886283",
  "Simon Mauras": "7632900ca95deee6",
  "Souvik Ghosh": "358c4531d52359ee",
  "Sven K\u00f6hler": "e804d7b92cba6e10",
  "Tali Dekel": "e155ef8258ffd018",
  "Tianyi Zhang": "d80a06ebac223764",
  "Tomer Wolfson": "2ae638a430191038",
  "Uri Shaham": "957b22a4963d4769",
  "Uri Shaked": "a799bcd83ed8bb85",
  "Uri Yechiali": "488a9f3b63303971",
  "Vladlen Koltun": "b2e01816b7040cd6",
  "Yael Amsterdamer": "55cd91c280d6c503",
  "Yossi Matias": "940c429e8f6c4d93",
  "Yossi Yovel": "6dcc2b84d731b180",
  "Yuval Moskovitch": "c9e758c89af6d72f",
  "Mooly Sagiv": "0adf180212bea4c2",
  "Guy Even": "5d0d5031faada8ca",
  "Nahum Kiryati": "538217031a982c30",
  "Uri Erez": "09456ba711250a48",
  "Goren Gordon": "839ba0c1a18aa2cc",
  "Eyal Ben-Dor": "1a9e027f012d8c23",
  "Arnaldo Mayer": "dbe903eca9c63e1b",
  "Hadar Averbuch-Elor": "934806be9f2a7121",
  "Eli Konen": "fa3aa7b5f41f5aec",
  "Itzhak Benenson": "ef614ed024dd2720",
  "Amiram Moshaiov": "6f601f341eda6b47",
  "Lior Drukker": "ca4d329ef17c7c3f",
  "Slava Novgorodov": "8a3ca9f3a29e2031",
  "Kathy Razmadze": "f3da755990044b07",
  "Noam Solomon": "f36f4b5385fe9c96",
  "Yair Be'ery": "39d14d5d7e1ff05c",
  "Brit Youngmann": "79910ed2509becf0",
  "Eliad Tsfadia": "f074407f54d5654e",
  "Danny Vainstein": "914c835819bafa42",
  "Amit Somech": "9a04f07a4fae0410",
  "Lawrence Horwitz": "90e56b68c7d9f8d1",
  "Jad Silbak": "a47814aae42ba828",
  "Omri Shmueli": "755e8fda8ea918d0",
  "Eliran Kachlon": "eb033dfad4fcd63a",
  "Liron Schiff": "b76e560e3692f16f",
  "Itzhak Omer": "28f9acc72b6f9ef0",
  "Yoni Zohar": "76344eb7c36916b2",
  "Shlomo Zach": "b806dc20be1bb292",
  "Michael M. Bronstein": "ff22b2ab3c119f05",
  "Noam Touitou": "4c1c678f69b3c2c1",
  "Doron Mukhtar": "c240db1301dbb61c",
  "Neil Gandal": "44c33a7325182641",
  "Rafi Nachmias": "9840b7c0e9cf35c7",
  "Galia Shabtai": "1e54f18abf6b5724",
  "Ilana Dubovi": "0d404e1bce4cdb5f",
  "Moshe Unger": "5ad817cb142665f6",
  "Shai Dekel": "b3be9df5f9d24cdc",
  "Pavel Kishcha": "19ff6904760b82d6",
  "D. Leviatan": "380460985f61a931",
  "Boris Starobinets": "fecb9b2651b8311b",
  "Sarel Cohen": "4e5f6dac2373a4d5",
  "Yuval Bistritz": "0fbe968429287b4a",
  "Oded Nir": "8cc929758c06c75d",
  "Jacob Glazer": "a6037caf8aa8e768",
  "Leonid Shaikhet": "a422e76592ec9476",
  "Moshe Sulamy": "5d1ed43eeae6aae6",
  "Rafi Shalom": "aba6b1c49ea20b42",
  "Evgeny Kagan": "363c88d827aea27e",
  "Amitai Uzrad": "7c4545d93bc8da8e",
  "Tomasz Ponitka": "01869cb1c21dd28a",
  "Omri N. Solan": "b0adbbc894fdf9b9",
  "Shlomo Weiss": "9d881978f76c4026",
  "Mykhaylo Tyomkyn": "3b25cdd1241158a0",
  "Dov Samet": "bf209a8162b7ce4c",
  "Gila Notesco": "8a8b5ded5abb1a88",
  "Eran Stark": "2d497854d596f8f2",
  "Marc Schoenauer": "2b09b04fca2a4301",
  "Frank Mousset": "90871651c0d63f42",
  "Sagi Jaffe-Dax": "401f7d2588dc2575"
 },
 "sample": [
  "Amir Ban",
  "Amit Somech",
  "Arnaldo Mayer",
  "Aviv A. Mezer",
  "Aviv Rosenberg",
  "Bar Alon",
  "Brit Youngmann",
  "D. Leviatan",
  "David Burshtein",
  "David M. Steinberg",
  "Dov Te'eni",
  "Edith Cohen",
  "Ehud Lehrer",
  "Eli Konen",
  "Eliran Kachlon",
  "Eran Bamani",
  "Eran Stark",
  "Gali Zimmerman-Moreno",
  "George Weiss",
  "Goren Gordon",
  "Guy Even",
  "Itay Cohen",
  "Itzhak Omer",
  "Jad Silbak",
  "Julia Kempe",
  "Kathy Razmadze",
  "Kun Liu",
  "Lawrence Horwitz",
  "Leah Epstein",
  "Leonid Shaikhet",
  "Michael M. Bronstein",
  "Mykhaylo Tyomkyn",
  "Noam Touitou",
  "Oded Nir",
  "Oded Regev",
  "Omri Shmueli",
  "Rafi Shalom",
  "Ran Canetti",
  "Sarel Cohen",
  "Shlomo Weiss",
  "Simon Mauras",
  "Sven K\u00f6hler",
  "Tali Dekel",
  "Tomasz Ponitka",
  "Tomer Wolfson",
  "Uri Shaham",
  "Uri Yechiali",
  "Vladlen Koltun",
  "Yael Amsterdamer",
  "Yuval Bistritz"
 ],
 "reviewer": "codex-stage2-tau-r4-independent-1204",
 "verdicts": [
  {
   "name": "Amir Ban",
   "source_id": "https://dblp.org/pid/06/9874",
   "frozen_fingerprint": "07b81a3912b9aa9a",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Amit Somech",
   "source_id": "https://openalex.org/A5040655769",
   "frozen_fingerprint": "9a04f07a4fae0410",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Arnaldo Mayer",
   "source_id": "https://openalex.org/A5047294219",
   "frozen_fingerprint": "dbe903eca9c63e1b",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Actual CRIS person has Senior Lecturer Diagnostic Imaging. No primary-owned identifier bridge or explicit independently timed own-lab/PhD/PI basis is proved for this exact source actor; retain the literal role without converting it into ordinary Professor. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/arnaldo-mayer/",
     "sha256": "25ddeca230d0d845d3bd7932a4956a4874360751767c9e85a1a0e7826f569b67",
     "observed": "2026-12-03T22:20:50",
     "quote": "Arnaldo Mayer - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Arnaldo Mayer Doctor Senior Lecturer , Faculty of Medicine , Diagnostic Imaging 2002 2027 Research activity per year Overview Fi",
     "match": "Arnaldo Mayer",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/arnaldo-mayer/",
     "sha256": "25ddeca230d0d845d3bd7932a4956a4874360751767c9e85a1a0e7826f569b67",
     "observed": "2026-12-03T22:20:50",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Arnaldo Mayer Doctor Senior Lecturer , Faculty of Medicine , Diagnostic Imaging 2002 2027 Research activity per year Overview Fingerprint Network Research output (59) Similar Profiles (1) Fingerprint Dive into the research topics where Arnaldo Mayer is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Denoising Keyphrases 100% Brain MRI Keyphrases 95% Magnetic Resonance Imaging Medicine ",
     "match": "Arnaldo Mayer",
     "offset": 335
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/arnaldo-mayer/",
     "sha256": "25ddeca230d0d845d3bd7932a4956a4874360751767c9e85a1a0e7826f569b67",
     "observed": "2026-12-03T22:20:50",
     "quote": "ne , Diagnostic Imaging 2002 2027 Research activity per year Overview Fingerprint Network Research output (59) Similar Profiles (1) Fingerprint Dive into the research topics where Arnaldo Mayer is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Denoising Keyphrases 100% Brain MRI Keyphrases 95% Magnetic Resonance Imaging Medicine and Dentistry 88% Low Drug Dose Medicine and Dentistry 81% Ultra-low Dose Keyphrases 73% Radiologists Keyphrases 71% Cardiac Magnetic Resonance Imaging (cMRI) Keyphrases 70% Ultra-low-dose CT Keyphrases 69% View full fingerprint Collabo",
     "match": "Arnaldo Mayer",
     "offset": 571
    }
   ]
  },
  {
   "name": "Aviv A. Mezer",
   "source_id": "https://dblp.org/pid/87/2483",
   "frozen_fingerprint": "2b2409724e070e29",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Aviv Rosenberg",
   "source_id": "https://dblp.org/pid/225/9369-2",
   "frozen_fingerprint": "c745551ecb872631",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Actual provider-owned homepage states Google Research Senior Research Scientist and explicitly former TAU PhD advised by Yishay Mansour. The retained unit page is a research-student listing, not a faculty appointment. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en.cs.tau.ac.il/computer/research_students",
     "sha256": "2fd11fb0f0ec4e3dab54fa86968ef1378fab6c1df4aa892724c3266552aa116b",
     "observed": "2026-12-03T18:51:21",
     "quote": "one HTML alt attribute: Email HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Aviv Rosenberg HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Michael Rotman HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Mark Rozanov HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Itay Sason HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Ori Sberlo HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Omri Shmueli ",
     "match": "Aviv Rosenberg",
     "offset": 15177
    },
    {
     "url": "https://en.cs.tau.ac.il/computer/research_students",
     "sha256": "2fd11fb0f0ec4e3dab54fa86968ef1378fab6c1df4aa892724c3266552aa116b",
     "observed": "2026-12-03T18:51:21",
     "quote": "Research field:TBD Advisor: Dr. Nadav Cohen Location: | | Rubin Ohad Research Field: Retrieval Augmented Language Models Advisor: Prof. Jonathan Berant Location: Checkpoint 261 \u200b\u200b Rosenberg Aviv Research Field: TBD Advisor: Prof. Yishay Mansour Location: Check Point 464 | | Rotman Michael Research Field: Development of Machine Learning Methods to Physics Advisor: Prof. Lior Wolf Location: | \u200b | Rozanov Mark Research Field: Deep Learning Framework for Structural Analysis of Single Particle Cryo-EM Maps Advisor: Prof. Haim Wolfson Location: | \u200b | Sason Itay Research Field: TBD Advisor: Prof. Roded Sharan Location: | \u200b | \u200b Sberlo Ori Resea",
     "match": "Rosenberg Aviv",
     "offset": 5858
    }
   ]
  },
  {
   "name": "Bar Alon",
   "source_id": "https://dblp.org/pid/187/5662",
   "frozen_fingerprint": "41d0d59efdf60b60",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Brit Youngmann",
   "source_id": "https://openalex.org/A5026215174",
   "frozen_fingerprint": "79910ed2509becf0",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://amirgilad.github.io/",
     "sha256": "e786425397c3d36ce8b001b40c3fd7c5c2b7b8ddc09641046973c613fd959f8f",
     "observed": "2026-12-03T22:19:58",
     "quote": "KDD . PDF Link Avia Asael , Daniel Deutch , Nave Frost , Amir Gilad (2026). Realistic Counterfactual Explanations via Denial Constraints . In KDD . PDF Shunit Agmon , Itai Manor , Brit Youngmann , Benny Kimelfeld , Amir Gilad (2026). MonoTune: Analyzing Trend Deviations through Database Repair . In SIGMOD (Demonstration). PDF Avia Asael , Nave Frost , Amir Gilad , Daniel Deutch (2026). CoDeC: Constraints-Guided Diverse Counterfactuals . In EDBT (Demonstration). PDF Link Chenjie Li , Amir Gilad , Boris Glavic , Zhengjie Miao , Sudeepa Roy (2025). Refining Labeling Functions with Limited Labeled Data . In KDD . Link Hadasa Kaufman , Nadav",
     "match": "Brit Youngmann",
     "offset": 2775
    }
   ]
  },
  {
   "name": "D. Leviatan",
   "source_id": "https://openalex.org/A5057868361",
   "frozen_fingerprint": "380460985f61a931",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Initial-only sampled author remains unowned. The literal primary Dany[Dany Leviatan] institutional person is Emeritus; neither that expansion nor an independent-PI basis is inferred from the initial or publication counts. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en-exact-sciences.tau.ac.il/math/our-researchers",
     "sha256": "d65d35900fe54a932f16b37606699a5500ca06af64aba4987909db648e8b2dc9",
     "observed": "2026-12-03T11:54:22",
     "quote": "og Emeritus Prof. Moshe Jarden Emeritus Prof. Abraham[aba] Klein Emeritus Prof. Aldo[Joram] Lazar Emeritus Prof. Ehud[Ehud Lehrer] Lehrer Emeritus Prof. Arie Levant Emeritus Prof. Dany[Dany Leviatan] Leviatan Emeritus Prof. David Levin Emeritus Prof. Uri Liberman Emeritus Prof. Isaac Meilijson Emeritus Prof. Vitali Milman Emeritus Prof. Alexander Olevskii Emeritus Prof. Victor[Malkin] Palamodov Retired Dr. Alona Raviv Retired Prof. Philip Rosenau Emeritus Prof. Shmuel Rosset Emeritus Dr. Inna Scherbak Prof. Steven Schochet Emeritus Prof. Evgenii Shustin Emeritus Prof. Gregory Sivashinsky Emeritus Prof. Mikhail Sodin Emeritus Prof. David Sou",
     "match": "Dany[Dany Leviatan",
     "offset": 4381
    },
    {
     "url": "https://english.tau.ac.il/profile/leviatan",
     "sha256": "75cada81d1bbae95811849d5cb17313bd10b9ce3343277bc1d335382b48e8d77",
     "observed": "2026-12-03T19:03:11",
     "quote": "Prof. Dany[Dany Leviatan] Leviatan | Tel Aviv University Top menu Main menu Main Content Strategy Libraries Staff List \u05e2\u05d1\u05e8\u05d9\u05ea \u0639\u0631\u0628\u064a \u4e2d\u6587\u7f51 \u0420\u0443\u0441\u0441\u043a\u0438\u0439 Inquiry Portal Student Portal Registration Search This site Global search About Our Story Strategy Newsroom International Ranking History TAU Review Magazine Prizes and Honors Message from the President Sustainability Organization Departments and Administrative Offices Office of the President Office of the Rector TAU Leadership Ac",
     "match": "Dany[Dany Leviatan",
     "offset": 6
    },
    {
     "url": "https://english.tau.ac.il/profile/leviatan",
     "sha256": "75cada81d1bbae95811849d5cb17313bd10b9ce3343277bc1d335382b48e8d77",
     "observed": "2026-12-03T19:03:11",
     "quote": "arch Partners Joint Teaching & Degrees Mobility Programs Customized & Faculty-Led Programs Current Joint Funding Opportunities You are here Homepage of Tel Aviv University > Prof. Dany[Dany Leviatan] Leviatan Prof. Dany[Dany Leviatan] Leviatan Emeritus in School of Mathematical Sciences Email: leviatan@tauex.tau.ac.il Phone: 03-6408363 My CRIS profile: My CRIS profile Website: Website Office: Schreiber, 226 Quick navigation: Hebrew \u05d1\u05d9\u05d4\"\u05e1 \u05dc\u05de\u05ea\u05de\u05d8\u05d9\u05e7\u05d4 \u05d0\u05de\u05e8\u05d9\u05d8\u05d5\u05e1 About TAU Academic Units Campus Map Transport & Parking Emergency Contacts Phone Directory Dean of Students Sexual Harassment Prevention Student Union Computer Services Academic Calendar Li",
     "match": "Dany[Dany Leviatan",
     "offset": 3290
    },
    {
     "url": "https://english.tau.ac.il/profile/leviatan",
     "sha256": "75cada81d1bbae95811849d5cb17313bd10b9ce3343277bc1d335382b48e8d77",
     "observed": "2026-12-03T19:03:11",
     "quote": " attribute: Search HTML title attribute: Discover TAU Shop HTML aria-label attribute: breadcrumbs HTML title attribute: Homepage of Tel Aviv University HTML title attribute: Prof. Dany[Dany Leviatan] Leviatan HTML alt attribute: Prof. Dany[Dany Leviatan] Leviatan HTML title attribute: Prof. Dany[Dany Leviatan] Leviatan HTML alt attribute: Prof. Dany[Dany Leviatan] Leviatan HTML alt attribute: Tel Aviv University Logo",
     "match": "Dany[Dany Leviatan",
     "offset": 5005
    }
   ]
  },
  {
   "name": "David Burshtein",
   "source_id": "https://dblp.org/pid/96/6928",
   "frozen_fingerprint": "185be1e58882ce4d",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Actual DBLP-owned homepage gives full-Professor-from2007 biography; current CRIS explicitly labels Full Professor(Emeritus). Retirement timing and an independent own-PI basis in2016\u20132026 are unresolved in these retained sources. Do not recast current Emeritus as ordinary professor or merge with the distinct admitted biology person David/Dudu Burstein. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/david-burshtein/",
     "sha256": "7818c460d79fb672ab746d7d1d9655f9c764cf16fef0bc43e9f559f1bf11c3a2",
     "observed": "2026-12-03T22:23:40",
     "quote": "David Burshtein - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile David Burshtein Professor Full Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering Former affiliati",
     "match": "David Burshtein",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/david-burshtein/",
     "sha256": "7818c460d79fb672ab746d7d1d9655f9c764cf16fef0bc43e9f559f1bf11c3a2",
     "observed": "2026-12-03T22:23:40",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile David Burshtein Professor Full Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering Former affiliations Full Professor , Faculty of Engineering , School of Electrical Engineering Full Professor , Faculty of Engineering , Department of Electrical Engineering - Systems Associate Professor , Faculty of Engineering , Department of Electrical Engineering - Systems Associate Professor , Faculty of Engineering , Engineering General https://",
     "match": "David Burshtein",
     "offset": 337
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/david-burshtein/",
     "sha256": "7818c460d79fb672ab746d7d1d9655f9c764cf16fef0bc43e9f559f1bf11c3a2",
     "observed": "2026-12-03T22:23:40",
     "quote": "/0000-0001-7255-1360 1985 \u2026 2025 Research activity per year Overview Fingerprint Network Research output (110) Similar Profiles (1) Fingerprint Dive into the research topics where David Burshtein is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles LDPC Codes Keyphrases 100% Block Size Keyphrases 46% Polar Codes Keyphrases 44% low-density parity-check code Computer Science 40% Probability Mathematics 31% Upper Bound Mathematics 31% Belief Propagation Computer Science 29% Linear Programming Computer Science 27% View full fingerprint Collaborations and top research ar",
     "match": "David Burshtein",
     "offset": 991
    }
   ]
  },
  {
   "name": "David M. Steinberg",
   "source_id": "https://dblp.org/pid/60/7817",
   "frozen_fingerprint": "e52333448c5bff03",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Retained mathematics roster labels David Steinberg Emeritus. Neither source-owned association to this exact numbered provider nor independently timed own-PI basis is established by that roster alone. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en-exact-sciences.tau.ac.il/math/our-researchers",
     "sha256": "d65d35900fe54a932f16b37606699a5500ca06af64aba4987909db648e8b2dc9",
     "observed": "2026-12-03T11:54:22",
     "quote": " Prof. Shmuel Rosset Emeritus Dr. Inna Scherbak Prof. Steven Schochet Emeritus Prof. Evgenii Shustin Emeritus Prof. Gregory Sivashinsky Emeritus Prof. Mikhail Sodin Emeritus Prof. David Soudry Emeritus Prof. David Steinberg Emeritus Prof. Arie Tamir Emeritus Prof. Marc Teboulle Emeritus Prof. Eli Turkel Emeritus Prof. Uri[Uri] Yechiali Emeritus Faculty of Exact Sciences About the Faculty Message from the Dean Chairs Institutes, Endowments & Prizes Awards & Prizes Rector's List & Dean's List In Memoriam Events & Conferences News Contact and Visitor Information Staff & Administration Faculty Council Faculty Committees Faculty Administration & Student Secretariat Exce",
     "match": "David Soudry Emeritus Prof. David Steinberg",
     "offset": 4840
    }
   ]
  },
  {
   "name": "Dov Te'eni",
   "source_id": "https://dblp.org/pid/57/4937",
   "frozen_fingerprint": "1adbba60b4d97cfb",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Edith Cohen",
   "source_id": "https://dblp.org/pid/40/1039",
   "frozen_fingerprint": "4766d295e1f66989",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Student-advisor mention and a2014\u20132016center research report show real computing work, with the report explicitly labeling IDC Herzliya. They do not establish a source-owned TAU ordinary appointment or a timed nonladder own-PI basis for this exact provider. No institution is reassigned by name. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en.cs.tau.ac.il/computer/research_students",
     "sha256": "2fd11fb0f0ec4e3dab54fa86968ef1378fab6c1df4aa892724c3266552aa116b",
     "observed": "2026-12-03T18:51:21",
     "quote": " Advisors: Prof. Lior Wolf Research Field: Unsupervised machine learning Shechner Moshe Research Field: Adaptive Data Analysis and Data Privacy Advisors: Dr. Uri Stemmer and Prof. Edith Cohen Shmueli Omri Research Field: TBD Advisors: Dr Nir Bitansky and Prof. Zvika Brakerski Location: | \u200b | Silbak Jad Research Field: Reliable and Secure Communication for Computational Channels Advisor: Prof. Iftach Haitner & Prof. Ronen Shaltiel, University of Haifa Email: jadsilbak@gmail.com Tavori Jhonatan Advisors: Prof. Hanoch Levy Location: Check Point 145 | \u200b Trabish David Research Field: Scaling Symbolic Execution Using On-Demand Analysis Adv",
     "match": "Edith Cohen",
     "offset": 6572
    },
    {
     "url": "https://en-cyber.tau.ac.il/sites/cyberstudies-english.tau.ac.il/files/media_server/cyber%20center/Report%202014-2016.pdf",
     "sha256": "9ea9a3a7f05124a81929c5b58e7e2619b9e007de2355530f0fbb852f83507456",
     "observed": "2026-12-03T18:48:54",
     "quote": "                                    other DDoS Attacks\nCyber, Space and Nuclear Weapons Analogies, Interrelations and                               Yehuda Afek, Anat Bremler-Barr, Edith Cohen (IDC Herzliya) . . . . . . . . 63\nDifferences in forming National Strategy \u2013 A Comparative Analysis of the\nUnited States and Russia (USSR)                                                              Guiding and Incentivizing Cyber-Security Behavior\nAmir Lupovici, Deganit Paikowsky, Or Rabinowitz (HUJI), Dimitry (Dima)                       Eran Toch . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 64\nAdamsky (IDC Herz",
     "match": "Edith Cohen",
     "offset": 9672
    },
    {
     "url": "https://en-cyber.tau.ac.il/sites/cyberstudies-english.tau.ac.il/files/media_server/cyber%20center/Report%202014-2016.pdf",
     "sha256": "9ea9a3a7f05124a81929c5b58e7e2619b9e007de2355530f0fbb852f83507456",
     "observed": "2026-12-03T18:48:54",
     "quote": "Joachim Meyer; Ronen Avraham                           Evolving Cyber-Threats and Countermeasures: Mathematical, Behavioral and Legal Perspectives\n\nYehuda Afek; Anat Bremler-Barr; Edith Cohen (IDC)      Extracting Signatures and Filters for Zero-day Sophisticated DNS and other DDoS Attacks\n\nEran Toch                                              Guiding and Incentivizing Cyber-Security Behavior\n\nTova Milo; Daniel Deutch                               Infrastructure for Cyber Threat Information Sharing\n\nLior Tabansky; Margarita Jaitner (Swedish              Hostile Influence Operations via Social Media: A Cybersecurity Issue? Assessing ",
     "match": "Edith Cohen",
     "offset": 32684
    },
    {
     "url": "https://en-cyber.tau.ac.il/sites/cyberstudies-english.tau.ac.il/files/media_server/cyber%20center/Report%202014-2016.pdf",
     "sha256": "9ea9a3a7f05124a81929c5b58e7e2619b9e007de2355530f0fbb852f83507456",
     "observed": "2026-12-03T18:48:54",
     "quote": "nt.\n\n\n\n62   The Blavatnik ICRC | Activity report 2014-2016\n\fExtracting Signatures and Filters for Zero-day Sophisticated DNS and other DDoS Attacks\nYehuda Afek, Anat Bremler-Barr, Edith Cohen (IDC Herzliya)\nDistributed Denial of Service (DDoS) attacks keep being the number one worry of       attacks and DNS amplification attacks. These attacks require the adaptation and\nmany infrastructure providers as well as of different enterprises. Usually not only   extension of our basic tool to deal with these new attacks. Moreover, some of\nthe targeted victim suffers, but there is collateral damage and the neighboring       the new DNS attack",
     "match": "Edith Cohen",
     "offset": 210204
    }
   ]
  },
  {
   "name": "Ehud Lehrer",
   "source_id": "https://dblp.org/pid/58/605",
   "frozen_fingerprint": "cc15fb7c89e2bed2",
   "verdict": "pass",
   "fixed": false,
   "evidence": "The retained institution roster says Emeritus. Bibliographic/game-theory references and undated former faculty facts do not establish an independently timed own-lab/PI basis in the window. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en-exact-sciences.tau.ac.il/math/our-researchers",
     "sha256": "d65d35900fe54a932f16b37606699a5500ca06af64aba4987909db648e8b2dc9",
     "observed": "2026-12-03T11:54:22",
     "quote": ". Dan Haran Emeritus Prof. Refael Hassin Emeritus Prof. Marcel Herzog Emeritus Prof. Moshe Jarden Emeritus Prof. Abraham[aba] Klein Emeritus Prof. Aldo[Joram] Lazar Emeritus Prof. Ehud[Ehud Lehrer] Lehrer Emeritus Prof. Arie Levant Emeritus Prof. Dany[Dany Leviatan] Leviatan Emeritus Prof. David Levin Emeritus Prof. Uri Liberman Emeritus Prof. Isaac Meilijson Emeritus Prof. Vitali Milman Emeritus Prof. Alexander Olevskii Emeritus Prof. Victor[Malkin] Palamodov Retired Dr. Alona Raviv Retired Prof. Philip Rosenau Emeritus Prof. Shmuel Rosset Emeritus Dr. Inna Scherbak Prof. Steven Schochet Emeritus Prof. Evgenii Shustin Emeritus Prof. Greg",
     "match": "Ehud[Ehud Lehrer",
     "offset": 4314
    },
    {
     "url": "https://authors.repec.org/pro/pgi34/",
     "sha256": "c3e6e459555eca89b06462456f95ba5aa3b664fa0ed7e8b0ee24a6084e0f495e",
     "observed": "2026-12-03T22:21:33",
     "quote": "ndom Matching (repec:hal:journl:hal-00753230) by Itzhak Gilboa & Akihiko Matsui The Value of Information - An Axiomatic Approach (repec:hal:journl:hal-00753232) by Itzhak Gilboa & Ehud Lehrer Global Games (repec:hal:journl:hal-00753233) by Itzhak Gilboa & Ehud Lehrer Social Stability and Equilibrium (repec:hal:journl:hal-00753235) by Itzhak Gilboa & Akihiko Matsui Maxmin Expected Utility with Non-Unique Prior (repec:hal:journl:hal-00753237) by Itzhak Gilboa & David Schmeidler Duality in Non-Additive Expected Utility Theory (repec:hal:journl:hal-00753238) by Itzhak Gilboa Bounded Versus Unbounded Rationality: The Tyranny of the Weak (",
     "match": "Ehud Lehrer",
     "offset": 25754
    },
    {
     "url": "https://authors.repec.org/pro/pgi34/",
     "sha256": "c3e6e459555eca89b06462456f95ba5aa3b664fa0ed7e8b0ee24a6084e0f495e",
     "observed": "2026-12-03T22:21:33",
     "quote": "dition for the Stochastic Binary Choice Problem (repec:nwu:cmsems:818) by Itzhak Gilboa The Value of Information -- An Axiomatic Approach (repec:nwu:cmsems:835) by Itzhak Gilboa & Ehud Lehrer Numerical Representations of Imperfectly Ordered Preferences (A Unified Geometric Exposition (repec:nwu:cmsems:836) by Avraham Beja & Itzhak Gilboa Infinite Histories and Steady Orbits in Repeated Games (repec:nwu:cmsems:846) by Itzhak Gilboa & David Schmeidler A Note on the Consistency of Game Theory (repec:nwu:cmsems:847) by Itzhak Gilboa The Complexity of Eliminating Dominated Strategies (repec:nwu:cmsems:853) by Itzhak Gilboa & Ehud Kalai & ",
     "match": "Ehud Lehrer",
     "offset": 34394
    },
    {
     "url": "https://authors.repec.org/pro/pgi34/",
     "sha256": "c3e6e459555eca89b06462456f95ba5aa3b664fa0ed7e8b0ee24a6084e0f495e",
     "observed": "2026-12-03T22:21:33",
     "quote": "ms:870) by Itzhak Gilboa & Robert Lapson A Model of Random Matching (repec:nwu:cmsems:887) by Itzhak Gilboa & Akihiko Matsui Global Games (repec:nwu:cmsems:922) by Itzhak Gilboa & Ehud Lehrer Philosophical Applications of Kolmogorov's Complexity Measure (repec:nwu:cmsems:923) by Itzhak Gilboa Updating Ambiguous Beliefs (repec:nwu:cmsems:924) by Itzhak Gilboa & David Schmeidler Absorbent Stable Sets (repec:nwu:cmsems:935) by Itzhak Gilboa & Dov Samet Rationality and Ascriptive Science (repec:nwu:cmsems:943) by Itzhak Gilboa Linear Measures, the Gini Index and the Income-Equality Tradeoff (repec:nwu:cmsems:944) by Elchanan Ben Porath &",
     "match": "Ehud Lehrer",
     "offset": 35336
    }
   ]
  },
  {
   "name": "Eli Konen",
   "source_id": "https://openalex.org/A5054856006",
   "frozen_fingerprint": "fa3aa7b5f41f5aec",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Actual CRIS person has Associate Professor Diagnostic Imaging. It exposes no primary-owned ORCID or direct DOI/byline bridge to the sampled AID in these bounded originals; do not grant ownership from the same name or CT-publication counts. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/eli-konen/",
     "sha256": "bd70caa740983ca9aa641affc3ad2ba1285e89582a3a5d573a21b546e66d8250",
     "observed": "2026-12-03T22:25:20",
     "quote": "Eli Konen - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Eli Konen Professor Associate Professor , Faculty of Medicine , Diagnostic Imaging 1995 \u2026 2026 Research activity per year Overvi",
     "match": "Eli Konen",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/eli-konen/",
     "sha256": "bd70caa740983ca9aa641affc3ad2ba1285e89582a3a5d573a21b546e66d8250",
     "observed": "2026-12-03T22:25:20",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Eli Konen Professor Associate Professor , Faculty of Medicine , Diagnostic Imaging 1995 \u2026 2026 Research activity per year Overview Fingerprint Network Research output (214) Similar Profiles (1) Fingerprint Dive into the research topics where Eli Konen is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Computer Assisted Tomography Medicine and Dentistry 100% Magnetic Resonance Imagi",
     "match": "Eli Konen",
     "offset": 331
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/eli-konen/",
     "sha256": "bd70caa740983ca9aa641affc3ad2ba1285e89582a3a5d573a21b546e66d8250",
     "observed": "2026-12-03T22:25:20",
     "quote": ", Diagnostic Imaging 1995 \u2026 2026 Research activity per year Overview Fingerprint Network Research output (214) Similar Profiles (1) Fingerprint Dive into the research topics where Eli Konen is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Computer Assisted Tomography Medicine and Dentistry 100% Magnetic Resonance Imaging Medicine and Dentistry 99% Cardiac Magnetic Resonance Imaging (cMRI) Keyphrases 71% Radiologists Keyphrases 59% Computed Tomography Keyphrases 57% Systematic Review Medicine and Dentistry 53% Chest Radiograph Keyphrases 46% Computed Tomogr",
     "match": "Eli Konen",
     "offset": 573
    }
   ]
  },
  {
   "name": "Eliran Kachlon",
   "source_id": "https://openalex.org/A5017892006",
   "frozen_fingerprint": "eb033dfad4fcd63a",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Eran Bamani",
   "source_id": "https://dblp.org/pid/305/5319",
   "frozen_fingerprint": "b39779f3fe908cfd",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Eran Stark",
   "source_id": "https://openalex.org/A5077057455",
   "frozen_fingerprint": "2d497854d596f8f2",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Own CRIS ORCID matches sampled raw authorships, but CRIS role is explicitly former Senior Research Associate/Senior Lecturer. The January2023Sagol document body is an Our Researchers list; it does not by itself prove a specific own-lab/grant/PhD-supervision basis or dated ordinary appointment. Keep role and PI-basis evidence unresolved rather than infer a ladder role. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/eran-stark/",
     "sha256": "eba561efd1217607579acaaec6b21a537dedd9c9ebee23b03c4ce3240881b3ff",
     "observed": "2026-12-03T22:15:47",
     "quote": "Eran Stark - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Eran Stark Doctor Former affiliations Senior Research Associate (Former) , Faculty of Medicine , Physiology Pharmacology Senior ",
     "match": "Eran Stark",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/eran-stark/",
     "sha256": "eba561efd1217607579acaaec6b21a537dedd9c9ebee23b03c4ce3240881b3ff",
     "observed": "2026-12-03T22:15:47",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Eran Stark Doctor Former affiliations Senior Research Associate (Former) , Faculty of Medicine , Physiology Pharmacology Senior Lecturer (Former) , University-wide units , Neuroscience Senior Lecturer (Former) , Faculty of Medicine , Physiology Pharmacology https://orcid.org/0000-0002-2446-9140 2003 2026 Research activity per year Overview Fingerprint Network Research output (56) Similar Profiles (1) Fingerprint Dive into the research topics where Eran Sta",
     "match": "Eran Stark",
     "offset": 332
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/eran-stark/",
     "sha256": "eba561efd1217607579acaaec6b21a537dedd9c9ebee23b03c4ce3240881b3ff",
     "observed": "2026-12-03T22:15:47",
     "quote": "org/0000-0002-2446-9140 2003 2026 Research activity per year Overview Fingerprint Network Research output (56) Similar Profiles (1) Fingerprint Dive into the research topics where Eran Stark is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Optogenetics Neuroscience 100% Pyramidal Cell Neuroscience 75% Freely Moving Mice Keyphrases 66% Interneuron Neuroscience 50% Pyramidal Cells Keyphrases 49% Neural Activity Keyphrases 48% Local Field Potential Neuroscience 41% In Vivo Neuroscience 39% View full fingerprint Collaborations and top research areas from the la",
     "match": "Eran Stark",
     "offset": 784
    },
    {
     "url": "https://sagol.tau.ac.il/sites/sagol.tau.ac.il/files/media_server/all-units/sagol%20school/PI-list-Sagol%20School-of-neuroscience.pdf",
     "sha256": "2ff54e173a94654e092cce11f929a913eb44e13e7af761889ae553dd0dea801c",
     "observed": "2026-12-03T18:59:07",
     "quote": "       Yossi Yovel\n\f SAGOL SCHOOL OF NEUROSCIENCE\n         OUR RESEARCHERS\n\n\n\n\n              Anan Moran\n              Arseny Finkelstein\n              Bernard Attali\n              Eran Stark\nSYSTEM &\n              Hezy Yeshurun\nPHYSIOLOGICAL\nNEUROSCIENCE I l a n a L o t a n\n              Inbal Ben-Ami Bartal\n              Inna Slutsky\n              Mark Shein-Idelson\n              Matti Mintz\n              Michael Margaliot\n              Moshe Parnas\n              Noga Kronfeld-Schor\n              Oded Rechavi\n              Pablo Blinder\n              Rivi Tauman\n              Shamgar Ben-Eliyahu\n              Tal Laviv\n            ",
     "match": "Eran Stark",
     "offset": 9943
    }
   ]
  },
  {
   "name": "Gali Zimmerman-Moreno",
   "source_id": "https://dblp.org/pid/94/6550",
   "frozen_fingerprint": "6602875c8a286dc4",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "George Weiss",
   "source_id": "https://dblp.org/pid/75/3872",
   "frozen_fingerprint": "ac0ec92a10e0e0db",
   "verdict": "fail",
   "fixed": false,
   "evidence": "The exact retained DBLP person literally owns this original TAU primary homepage. Current CRIS rank is Emeritus and must stay nonladder. Own page explicitly states PI on ConFlex startedOctober2017, ownPhDstudents and technical control/discretization research. This is positive independent-PI evidence in the2016\u20132026window; generic publication counts alone are not the PI proof. No ORCID or OpenAlex association is thereby admitted. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/george-weiss/",
     "sha256": "347491c08eb7704b93972cb5eaa87cc8714008bc526a372cd22856bc2d3abb0e",
     "observed": "2026-12-03T22:27:10",
     "quote": "George Weiss - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile George Weiss Professor Full Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering Former affiliations",
     "match": "George Weiss",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/george-weiss/",
     "sha256": "347491c08eb7704b93972cb5eaa87cc8714008bc526a372cd22856bc2d3abb0e",
     "observed": "2026-12-03T22:27:10",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile George Weiss Professor Full Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering Former affiliations Full Professor , Faculty of Engineering , School of Electrical Engineering Full Professor , Faculty of Engineering , Department of Electrical Engineering - Systems Faculty of Engineering , Department of Electrical Engineering - Systems https://orcid.org/0000-0002-9524-2795 1988 \u2026 2026 Research activity per year Overview Fingerprint",
     "match": "George Weiss",
     "offset": 334
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/george-weiss/",
     "sha256": "347491c08eb7704b93972cb5eaa87cc8714008bc526a372cd22856bc2d3abb0e",
     "observed": "2026-12-03T22:27:10",
     "quote": "rate, Well posedness of infinite dimensional linear systems, Weizmann Insittute Award Date: 19 Jan 1989 Supervised by Artstein, Zvi Fingerprint Dive into the research topics where George Weiss is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Linear System Mathematics 100% Semigroup Mathematics 76% Controller Keyphrases 71% Inverter Engineering 57% Synchronverter Keyphrases 52% Synchronous Machine Engineering 44% Virtual Synchronous Machine Keyphrases 41% Virtual Capacitor Keyphrases 40% View full fingerprint Collaborations and top research areas from the last",
     "match": "George Weiss",
     "offset": 1274
    }
   ]
  },
  {
   "name": "Goren Gordon",
   "source_id": "https://openalex.org/A5048980839",
   "frozen_fingerprint": "839ba0c1a18aa2cc",
   "verdict": "fail",
   "fixed": false,
   "evidence": "The literal English department card names Prof.GorenGordon, listsAI/ML/HRI methods, and owns the actual primary profile URI. Observed redirects reach the Hebrew primary profile that explicitly states present ownlab leadership and development of algorithms/robot implementations. That profile owns the exact CRIS UUID whose observed redirects reach GorenGordon CRIS, which literally ownsORCID0000-0002-8351-7034 matching3raw sampledOA authorships. This is an owned URL/ORCID chain, not a romanization or same-name grant. Keep former CRISrank as printed and current source point separate; infer no faculty start. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/goren-gordon/",
     "sha256": "d31a7006cc9e0ce97f8a69a29b8302f3078beec746466dff66fcae7bc65cd717",
     "observed": "2026-12-03T22:27:30",
     "quote": "Goren Gordon - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Goren Gordon Professor Former affiliations Associate Professor (Former) , Faculty of Engineering , School of Industrial Engineer",
     "match": "Goren Gordon",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/goren-gordon/",
     "sha256": "d31a7006cc9e0ce97f8a69a29b8302f3078beec746466dff66fcae7bc65cd717",
     "observed": "2026-12-03T22:27:30",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Goren Gordon Professor Former affiliations Associate Professor (Former) , Faculty of Engineering , School of Industrial Engineering Senior Lecturer (Former) , Faculty of Engineering , School of Industrial Engineering https://orcid.org/0000-0002-8351-7034 2003 2026 Research activity per year Overview Fingerprint Network Research output (118) Similar Profiles (1) Fingerprint Dive into the research topics where Goren Gordon is active. These topic labels come fr",
     "match": "Goren Gordon",
     "offset": 334
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/goren-gordon/",
     "sha256": "d31a7006cc9e0ce97f8a69a29b8302f3078beec746466dff66fcae7bc65cd717",
     "observed": "2026-12-03T22:27:30",
     "quote": "rg/0000-0002-8351-7034 2003 2026 Research activity per year Overview Fingerprint Network Research output (118) Similar Profiles (1) Fingerprint Dive into the research topics where Goren Gordon is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Social Robots Keyphrases 100% Robotics Computer Science 74% Social Robot Computer Science 70% Decoherence Keyphrases 57% Qubit Keyphrases 38% Robot Computer Science 37% Dynamical Control Keyphrases 34% Entanglement Keyphrases 26% View full fingerprint Collaborations and top research areas from the last five years Recent e",
     "match": "Goren Gordon",
     "offset": 746
    },
    {
     "url": "https://en-engineering.tau.ac.il/Department_of_Industrial_Engineering/Industrial_Engineering",
     "sha256": "e0a9f157a06e649ac9f31d5204a8710088efa529be8b1c8996a1f2ac74380a93",
     "observed": "2026-12-03T18:52:14",
     "quote": "nd Machine Learning, Inference and Prediction Prof. Dan Yamin Laboratory Site Personalized Medicine, Healthcare Analytics, Digital Epidemiology, Infectious Diseases Modeling Prof. Goren Gordon Laboratory Site Artificial Intelligence, Machine Learning, Curiosity, Assessment, Human Robot Interaction, Education, Social Robots Prof. Eran Hanany Website Decision Theory, Game Theory, Operations Research, Economic Theory Prof. Eran Toch Website Privacy in Information Systems, Cyber-Security, Human-Computer Interaction, Decision-Making in Privacy and Security, Mobile Computing, Smart Cities, Urban Computing, Data Mining Prof. Erez Shmueli Lab",
     "match": "Goren Gordon",
     "offset": 1502
    },
    {
     "url": "https://sagol.tau.ac.il/sites/sagol.tau.ac.il/files/media_server/all-units/sagol%20school/PI-list-Sagol%20School-of-neuroscience.pdf",
     "sha256": "2ff54e173a94654e092cce11f929a913eb44e13e7af761889ae553dd0dea801c",
     "observed": "2026-12-03T18:59:07",
     "quote": " Daphna Joel\n               Dino Levy\n               Eli Eisenberg\nCOMPUTATIONAL& E r a n S t a r k\nTHEORETICAL    Gal Ribak\nNEUROSCIENCE\n               Galit Yovel\n               Goren Gordon\n               Hezy Yeshurun\n               Ido Tavor\n               Lilach Hadany\n               Marius Usher\n               Mark Shein-Idelson\n               Michael Margaliot\n               Nir Sochen\n               Nitzan Shahar\n               Noham Wolpe\n               Ran Gilad-Bachrach\n               Ron Shamir\n               Roni Katzir\n               Tamir Tuller\n               Uri Nevo\n               Yaniv Assaf\n               Yoav Ram",
     "match": "Goren Gordon",
     "offset": 7692
    }
   ]
  },
  {
   "name": "Guy Even",
   "source_id": "https://openalex.org/A5064059676",
   "frozen_fingerprint": "5d0d5031faada8ca",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Own CRIS rank is Full Professor(Emeritus). The exact ORCID/bibliographic algorithm records do not supply an independent own-PI basis; publication output alone does not admit a nonladder professor. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/guy-even/",
     "sha256": "f03c5ece506fc8885f8363e9ea09c79595d3c5683bafe03658fafcca96522df2",
     "observed": "2026-12-03T22:27:40",
     "quote": "Guy Even - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Guy Even Professor Full Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering Former affiliations Ful",
     "match": "Guy Even",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/guy-even/",
     "sha256": "f03c5ece506fc8885f8363e9ea09c79595d3c5683bafe03658fafcca96522df2",
     "observed": "2026-12-03T22:27:40",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Guy Even Professor Full Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering Former affiliations Full Professor , Faculty of Engineering , School of Electrical Engineering Associate Professor , Faculty of Engineering , School of Electrical Engineering Associate Professor , Faculty of Engineering , Department of Electrical Engineering - Systems Senior Lecturer , Faculty of Engineering , Department of Electrical Engineering - Sy",
     "match": "Guy Even",
     "offset": 330
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/guy-even/",
     "sha256": "f03c5ece506fc8885f8363e9ea09c79595d3c5683bafe03658fafcca96522df2",
     "observed": "2026-12-03T22:27:40",
     "quote": "/0000-0001-5407-330X 1992 \u2026 2026 Research activity per year Overview Fingerprint Network Research output (147) Similar Profiles (1) Fingerprint Dive into the research topics where Guy Even is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Approximation Algorithms Computer Science 100% Edge Mathematics 83% Floating Point Computer Science 56% Probability Mathematics 48% Log-log Keyphrases 41% Approximation (Algorithm) Computer Science 40% Directed Graphs Computer Science 40% IEEE Floating Point Keyphrases 36% View full fingerprint Collaborations and top rese",
     "match": "Guy Even",
     "offset": 1054
    }
   ]
  },
  {
   "name": "Itay Cohen",
   "source_id": "https://dblp.org/pid/339/7646",
   "frozen_fingerprint": "ce9a0a63f6fb42cc",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Itzhak Omer",
   "source_id": "https://openalex.org/A5067823978",
   "frozen_fingerprint": "28f9acc72b6f9ef0",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Actual own CRIS rank is Full Professor(Emeritus), with no independently timed own-PI basis established. The separate student context Itzhak Itay is a different literal name and is not evidence for this actor. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en.cs.tau.ac.il/computer/research_students",
     "sha256": "2fd11fb0f0ec4e3dab54fa86968ef1378fab6c1df4aa892724c3266552aa116b",
     "observed": "2026-12-03T18:51:21",
     "quote": " Location: Schreiber, 321 | \u200b Herzig Roei Research Field: Image and Video Understanding with Structure in Deep Learning Advisor: Prof. Amir Globerson Location: Check Point 456 | | Itzhak Itay Advisors: Prof. Omer Levy Location: Checkpoint 261 | Ish-Shalom Oren Research Field: Scaling Symbolic Execution Advisor: DR. Noam Rinetzky Location: Schreiber, Open Space | \u200b | Ivgi Maor Research Field: Long range natural language understanding Advisor: Prof. Jonathan Berant Location: Checkpoint 261 | Katzir Oren Research Field: TBD Advisor: Prof. Daniel Cohen-Or Location: | \u200b | Leigh Itai Research Field: Tensors in Algebraic Complexity and Quantum Computation Advis",
     "match": "Itzhak Itay Advisors: Prof. Omer",
     "offset": 3939
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/itzhak-omer/",
     "sha256": "72a0ba839600832f8924ced78dad83e1fd2c84d801ac58f0b4982d7238500c1e",
     "observed": "2026-12-03T22:28:50",
     "quote": "Itzhak Omer - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Itzhak Omer Professor Full Professor (Emeritus) , Faculty of Exact Sciences , Department of Earth and Planetary Science Former a",
     "match": "Itzhak Omer",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/itzhak-omer/",
     "sha256": "72a0ba839600832f8924ced78dad83e1fd2c84d801ac58f0b4982d7238500c1e",
     "observed": "2026-12-03T22:28:50",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Itzhak Omer Professor Full Professor (Emeritus) , Faculty of Exact Sciences , Department of Earth and Planetary Science Former affiliations Full Professor , Faculty of Exact Sciences , Department of Earth and Planetary Science Associate Professor , Faculty of Exact Sciences , Department of Earth and Planetary Science Associate Professor , Faculty of Exact Sciences , Department of Geography and the Human Environment Senior Lecturer , Faculty of Exact Science",
     "match": "Itzhak Omer",
     "offset": 333
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/itzhak-omer/",
     "sha256": "72a0ba839600832f8924ced78dad83e1fd2c84d801ac58f0b4982d7238500c1e",
     "observed": "2026-12-03T22:28:50",
     "quote": "ests urban analytics, pedestrian modeling, walkability, spatial behavior, urban morphology, urban sustainability, spatial cognition Fingerprint Dive into the research topics where Itzhak Omer is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Tel Aviv Keyphrases 100% Israel Social Sciences 81% Pedestrian Social Sciences 68% Street Network Keyphrases 68% Metropolitan Area Social Sciences 48% Space Syntax Keyphrases 47% Judaism Social Sciences 46% Pedestrian Behavior Keyphrases 43% View full fingerprint Collaborations and top research areas from the last five ye",
     "match": "Itzhak Omer",
     "offset": 1296
    }
   ]
  },
  {
   "name": "Jad Silbak",
   "source_id": "https://openalex.org/A5086894856",
   "frozen_fingerprint": "a47814aae42ba828",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en.cs.tau.ac.il/computer/research_students",
     "sha256": "2fd11fb0f0ec4e3dab54fa86968ef1378fab6c1df4aa892724c3266552aa116b",
     "observed": "2026-12-03T18:51:21",
     "quote": "Data Analysis and Data Privacy Advisors: Dr. Uri Stemmer and Prof. Edith Cohen Shmueli Omri Research Field: TBD Advisors: Dr Nir Bitansky and Prof. Zvika Brakerski Location: | \u200b | Silbak Jad Research Field: Reliable and Secure Communication for Computational Channels Advisor: Prof. Iftach Haitner & Prof. Ronen Shaltiel, University of Haifa Email: jadsilbak@gmail.com Tavori Jhonatan Advisors: Prof. Hanoch Levy Location: Check Point 145 | \u200b Trabish David Research Field: Scaling Symbolic Execution Using On-Demand Analysis Advisor: Dr. Noam Rinetzky Location: | \u200b | Vinker Yael Advisors: Prof. Daniel Cohen-Or and Dr. Amit Bermano Wolfson",
     "match": "Silbak Jad",
     "offset": 6685
    }
   ]
  },
  {
   "name": "Julia Kempe",
   "source_id": "https://dblp.org/pid/k/JuliaKempe",
   "frozen_fingerprint": "e242baca817254a7",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Actual provider-owned homepage redirects to NYU. Its literal linked CV gives TAU Associate Professor11/09\u201308/14 and Senior Lecturer04/07\u201310/09, both before the2016window. Its later finance/NYU appointments do not extend TAU tenure into2016. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Kathy Razmadze",
   "source_id": "https://openalex.org/A5044808853",
   "frozen_fingerprint": "f3da755990044b07",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Kun Liu",
   "source_id": "https://dblp.org/pid/06/2592-2",
   "frozen_fingerprint": "4390047b03905522",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Lawrence Horwitz",
   "source_id": "https://openalex.org/A5027822907",
   "frozen_fingerprint": "90e56b68c7d9f8d1",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Actual institutional profile and CRIS record show Emeritus. Physics/quantum publication counts and real affiliation do not themselves prove independently timed own-PI eligibility. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/lawrence-horwitz/",
     "sha256": "e90ce37064d53aa25fcb254323eaf282785a314374bcbd4d008018b7f1f245f5",
     "observed": "2026-12-03T22:30:20",
     "quote": "Lawrence Horwitz - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Lawrence Horwitz Professor Full Professor (Emeritus) , Faculty of Exact Sciences , School of Physics and Astronomy 1957 \u2026 2026 R",
     "match": "Lawrence Horwitz",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/lawrence-horwitz/",
     "sha256": "e90ce37064d53aa25fcb254323eaf282785a314374bcbd4d008018b7f1f245f5",
     "observed": "2026-12-03T22:30:20",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Lawrence Horwitz Professor Full Professor (Emeritus) , Faculty of Exact Sciences , School of Physics and Astronomy 1957 \u2026 2026 Research activity per year Overview Fingerprint Network Research output (253) Similar Profiles (1) Fingerprint Dive into the research topics where Lawrence Horwitz is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Quantum Theory Physics 100% Stueckelberg Keyphras",
     "match": "Lawrence Horwitz",
     "offset": 338
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/lawrence-horwitz/",
     "sha256": "e90ce37064d53aa25fcb254323eaf282785a314374bcbd4d008018b7f1f245f5",
     "observed": "2026-12-03T22:30:20",
     "quote": "hysics and Astronomy 1957 \u2026 2026 Research activity per year Overview Fingerprint Network Research output (253) Similar Profiles (1) Fingerprint Dive into the research topics where Lawrence Horwitz is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Quantum Theory Physics 100% Stueckelberg Keyphrases 41% Covariant Mathematics 41% Relativistic Quantum Theory Keyphrases 29% Relativistic Quantum Mechanics Keyphrases 29% Scattering Theory Physics 26% Non-relativistic Keyphrases 26% Hilbert Spaces Physics 24% View full fingerprint Collaborations and top research areas fro",
     "match": "Lawrence Horwitz",
     "offset": 612
    },
    {
     "url": "https://english.tau.ac.il/profile/larry",
     "sha256": "3efbf6423abd671590e46049c95247058c50e6a280422e618cc538c9f85bc2d1",
     "observed": "2026-12-03T19:03:31",
     "quote": "Prof. Lawrence Horwitz | Tel Aviv University Top menu Main menu Main Content Strategy Libraries Staff List \u05e2\u05d1\u05e8\u05d9\u05ea \u0639\u0631\u0628\u064a \u4e2d\u6587\u7f51 \u0420\u0443\u0441\u0441\u043a\u0438\u0439 Inquiry Portal Student Portal Registration Search This site Global search About Our Story Strategy Newsroom International Ranking History TAU Review Magazine Prizes and Honors Message from the President Sustainability Organization Departments and Administrative Offices Office of the President Office of the Rector TAU Leadership Academic Sec",
     "match": "Lawrence Horwitz",
     "offset": 6
    },
    {
     "url": "https://english.tau.ac.il/profile/larry",
     "sha256": "3efbf6423abd671590e46049c95247058c50e6a280422e618cc538c9f85bc2d1",
     "observed": "2026-12-03T19:03:31",
     "quote": "arch Partners Joint Teaching & Degrees Mobility Programs Customized & Faculty-Led Programs Current Joint Funding Opportunities You are here Homepage of Tel Aviv University > Prof. Lawrence Horwitz Prof. Lawrence Horwitz Emeritus in School of Physics and Astronomy Email: larry@tauex.tau.ac.il Phone: 03-6408636 My CRIS profile: My CRIS profile Website: Website Office: Shenkar Physics, 206 Quick navigation: Research Education Academic Appointments Awards and Prizes Hebrew \u05d1\u05d9\u05d4\"\u05e1 \u05dc\u05e4\u05d9\u05d6\u05d9\u05e7\u05d4 \u05d5\u05d0\u05e1\u05d8\u05e8\u05d5\u05e0\u05d5\u05de\u05d9\u05d4 \u05d0\u05de\u05e8\u05d9\u05d8\u05d5\u05e1 Research Prof. Lawrence Horwitz has continued studies of a consistent classical and quantum theory in the framework of special relativity.",
     "match": "Lawrence Horwitz",
     "offset": 3278
    },
    {
     "url": "https://english.tau.ac.il/profile/larry",
     "sha256": "3efbf6423abd671590e46049c95247058c50e6a280422e618cc538c9f85bc2d1",
     "observed": "2026-12-03T19:03:31",
     "quote": " Website: Website Office: Shenkar Physics, 206 Quick navigation: Research Education Academic Appointments Awards and Prizes Hebrew \u05d1\u05d9\u05d4\"\u05e1 \u05dc\u05e4\u05d9\u05d6\u05d9\u05e7\u05d4 \u05d5\u05d0\u05e1\u05d8\u05e8\u05d5\u05e0\u05d5\u05de\u05d9\u05d4 \u05d0\u05de\u05e8\u05d9\u05d8\u05d5\u05e1 Research Prof. Lawrence Horwitz has continued studies of a consistent classical and quantum theory in the framework of special relativity. It has resulted in a new proof of a theorem used to find the ground state energy of a many-body system and a new stability analysis in statistical mechanics. He has studied a recent experiment showing interference in time and explained the results in terms of this theory. The theory for a proposed experiment which should demonstrate entangl",
     "match": "Lawrence Horwitz",
     "offset": 3621
    }
   ]
  },
  {
   "name": "Leah Epstein",
   "source_id": "https://dblp.org/pid/e/LeahEpstein",
   "frozen_fingerprint": "18a278cd2b4db0ff",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Leonid Shaikhet",
   "source_id": "https://openalex.org/A5067012309",
   "frozen_fingerprint": "a422e76592ec9476",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Michael M. Bronstein",
   "source_id": "https://openalex.org/A5013638126",
   "frozen_fingerprint": "ff22b2ab3c119f05",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Mykhaylo Tyomkyn",
   "source_id": "https://openalex.org/A5009339365",
   "frozen_fingerprint": "3b25cdd1241158a0",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Noam Touitou",
   "source_id": "https://openalex.org/A5064272947",
   "frozen_fingerprint": "4c1c678f69b3c2c1",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Oded Nir",
   "source_id": "https://openalex.org/A5031619280",
   "frozen_fingerprint": "8cc929758c06c75d",
   "verdict": "pass",
   "fixed": false,
   "evidence": "The unit directory contains Dr.Oded Nir without an ordinary faculty or independent-PI role. The sampled AID is not owned through that name mention; retain both role and identity uncertainties. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en-engineering.tau.ac.il/School-of-Electrical-Engineering/Our-Team?page=1&letter=All",
     "sha256": "c5969cbd65d503540ef3a9fec86fd8ca665b0c3b3bd697c97d17ee2f970c3a28",
     "observed": "2026-12-03T12:00:54",
     "quote": "ov Nadav Mishan Yarden Modan Naomi Nahari Eyal Naor Dr. Ben Nassi Wolfson Electrical Engineering, room 145 Prof. Amir Natan Wolfson Electrical Engineering, room 232 03-6408635 Dr. Oded Nir Hezi Nistani Benjamin Nyagaka Roy Orfaig Dr. Gedalia Oxman Prof. Boaz Patt-Shamir , room 213 03-6407036 03-6407095 Hadas Peery Dr. Alon[Alon Cohen] Peled-Cohen Wolfson Electrical Engineering, room 119 Moshe Peleg Idan Polak Arkadi Rafalovich , room 223 Dr. Dan Raphaeli Wolfson Electrical Engineering, room 117 03-6407051 03-6407095 Elad Raveh Prof. Dan Raviv , room 204 03-6408133 Yuval Resisi Kagan Roi Hadar Rosenberg Prof. Arie Ruzin Wolfson Ele",
     "match": "Oded Nir",
     "offset": 2194
    }
   ]
  },
  {
   "name": "Oded Regev",
   "source_id": "https://dblp.org/pid/r/OdedRegev",
   "frozen_fingerprint": "1780ef47a861dca5",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Omri Shmueli",
   "source_id": "https://openalex.org/A5086444457",
   "frozen_fingerprint": "755e8fda8ea918d0",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en.cs.tau.ac.il/computer/research_students",
     "sha256": "2fd11fb0f0ec4e3dab54fa86968ef1378fab6c1df4aa892724c3266552aa116b",
     "observed": "2026-12-03T18:51:21",
     "quote": "TML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Ori Sberlo HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Omri Shmueli HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: David Trabish HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Tomer Wolfson HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribut",
     "match": "Omri Shmueli",
     "offset": 15628
    },
    {
     "url": "https://en.cs.tau.ac.il/computer/research_students",
     "sha256": "2fd11fb0f0ec4e3dab54fa86968ef1378fab6c1df4aa892724c3266552aa116b",
     "observed": "2026-12-03T18:51:21",
     "quote": "rof. Lior Wolf Research Field: Unsupervised machine learning Shechner Moshe Research Field: Adaptive Data Analysis and Data Privacy Advisors: Dr. Uri Stemmer and Prof. Edith Cohen Shmueli Omri Research Field: TBD Advisors: Dr Nir Bitansky and Prof. Zvika Brakerski Location: | \u200b | Silbak Jad Research Field: Reliable and Secure Communication for Computational Channels Advisor: Prof. Iftach Haitner & Prof. Ronen Shaltiel, University of Haifa Email: jadsilbak@gmail.com Tavori Jhonatan Advisors: Prof. Hanoch Levy Location: Check Point 145 | \u200b Trabish David Research Field: Scaling Symbolic Execution Using On-Demand Analysis Advisor: Dr. Noa",
     "match": "Shmueli Omri",
     "offset": 6584
    }
   ]
  },
  {
   "name": "Rafi Shalom",
   "source_id": "https://openalex.org/A5014103787",
   "frozen_fingerprint": "aba6b1c49ea20b42",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Ran Canetti",
   "source_id": "https://dblp.org/pid/c/RanCanetti",
   "frozen_fingerprint": "f0d287d47ee8193f",
   "verdict": "pass",
   "fixed": false,
   "evidence": "CRIS explicitly lists former Professor roles with no appointment dates. The2014\u20132016collective-center scientific-committee report is retained as real positive activity, but it does not supply a precise in-window ordinary appointment or own-lab basis for the sampled owned-person record. No research-output-year range is treated as an appointment. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/ran-canetti/",
     "sha256": "cdc2b9a12a3287875771ce72eb27f1fe469edac812a3ace18b7d0dd8323909bd",
     "observed": "2026-12-03T22:35:20",
     "quote": "Ran Canetti - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Ran Canetti Professor Former affiliations Full Professor (Former) , Faculty of Exact Sciences , School of Computer Science and A",
     "match": "Ran Canetti",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/ran-canetti/",
     "sha256": "cdc2b9a12a3287875771ce72eb27f1fe469edac812a3ace18b7d0dd8323909bd",
     "observed": "2026-12-03T22:35:20",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Ran Canetti Professor Former affiliations Full Professor (Former) , Faculty of Exact Sciences , School of Computer Science and AI Associate Professor (Former) , Faculty of Exact Sciences , School of Computer Science and AI 1990 \u2026 2026 Research activity per year Overview Fingerprint Network Research output (184) Similar Profiles (1) Fingerprint Dive into the research topics where Ran Canetti is active. These topic labels come from the works of this person. T",
     "match": "Ran Canetti",
     "offset": 333
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/ran-canetti/",
     "sha256": "cdc2b9a12a3287875771ce72eb27f1fe469edac812a3ace18b7d0dd8323909bd",
     "observed": "2026-12-03T22:35:20",
     "quote": "puter Science and AI 1990 \u2026 2026 Research activity per year Overview Fingerprint Network Research output (184) Similar Profiles (1) Fingerprint Dive into the research topics where Ran Canetti is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Cryptography Computer Science 100% Obfuscation Computer Science 85% Universally Composable Keyphrases 74% Adversary Keyphrases 73% Interactivity Computer Science 66% Cryptographic Protocol Computer Science 66% Reference String Computer Science 58% Universally Composable Security Keyphrases 57% View full fingerprint Collab",
     "match": "Ran Canetti",
     "offset": 715
    },
    {
     "url": "https://en-cyber.tau.ac.il/sites/cyberstudies-english.tau.ac.il/files/media_server/cyber%20center/Report%202014-2016.pdf",
     "sha256": "9ea9a3a7f05124a81929c5b58e7e2619b9e007de2355530f0fbb852f83507456",
     "observed": "2026-12-03T18:48:54",
     "quote": "hat the ICRC requires.\n  \u2022 Prof. Avishai Wool, Deputy Director                                     5. Examine research proposals in order to choose research that will be\n  \u2022 Prof. Ran Canetti, Chairman of the Scientific Committee                    financed by the research fund and recommend the level of funding\n  \u2022 Dr. Yaniv Harel, Head of Research Strategy                                 to be received.\n  \u2022 Jacob Mendel, MBA, Head of Industry Research Cooperation                6. Recommend world-renowned scholars in the field that should be\n  \u2022 Gili Drob-Hiesten, Executive Director                                      invited to t",
     "match": "Ran Canetti",
     "offset": 21720
    },
    {
     "url": "https://en-cyber.tau.ac.il/sites/cyberstudies-english.tau.ac.il/files/media_server/cyber%20center/Report%202014-2016.pdf",
     "sha256": "9ea9a3a7f05124a81929c5b58e7e2619b9e007de2355530f0fbb852f83507456",
     "observed": "2026-12-03T18:48:54",
     "quote": "                                      members with extensive academic and scientific knowledge.\n                                                                            \u2022 Prof. Ran Canetti, Chairman of the Scientific Committee\n                                                                            \u2022 Major Gen. (Ret.) Prof. Isaac Ben Israel, the Head of the\n                                                                               Blavatnik ICRC\n                                                                            \u2022 Prof. Avishai Wool, the Deputy Director of the Blavatnik ICRC\n                                         ",
     "match": "Ran Canetti",
     "offset": 22570
    }
   ]
  },
  {
   "name": "Sarel Cohen",
   "source_id": "https://openalex.org/A5049884582",
   "frozen_fingerprint": "4e5f6dac2373a4d5",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Shlomo Weiss",
   "source_id": "https://openalex.org/A5070906001",
   "frozen_fingerprint": "9d881978f76c4026",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Actual primary/current CRIS rank is Associate Professor(Emeritus). Source publication topics and former ladder titles are retained but do not establish a dated independent own-PI basis. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/shlomo-weiss/",
     "sha256": "7735700146be2db8207af321b03a7cdc8a2061aeadabc6182f13fb04c3597201",
     "observed": "2026-12-03T22:36:20",
     "quote": "Shlomo Weiss - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Shlomo Weiss Professor Associate Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering Former affilia",
     "match": "Shlomo Weiss",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/shlomo-weiss/",
     "sha256": "7735700146be2db8207af321b03a7cdc8a2061aeadabc6182f13fb04c3597201",
     "observed": "2026-12-03T22:36:20",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Shlomo Weiss Professor Associate Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering Former affiliations Associate Professor , Faculty of Engineering , School of Electrical Engineering Associate Professor , Faculty of Engineering , Department of Electrical Engineering - Systems Senior Lecturer , Faculty of Engineering , Department of Electrical Engineering - Systems Senior Lecturer , Faculty of Engineering , Engineering General 1",
     "match": "Shlomo Weiss",
     "offset": 334
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/shlomo-weiss/",
     "sha256": "7735700146be2db8207af321b03a7cdc8a2061aeadabc6182f13fb04c3597201",
     "observed": "2026-12-03T22:36:20",
     "quote": ", Engineering General 1983 \u2026 2021 Research activity per year Overview Fingerprint Network Research output (82) Similar Profiles (1) Fingerprint Dive into the research topics where Shlomo Weiss is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Networks on Chips Computer Science 100% Scalar Keyphrases 99% Supercomputer Computer Science 90% Branch Prediction Computer Science 87% Network on chip Keyphrases 82% Deflection Routing Keyphrases 77% Multicore Computer Science 76% Routers Computer Science 76% View full fingerprint Research output !!Research output per ye",
     "match": "Shlomo Weiss",
     "offset": 953
    },
    {
     "url": "https://english.tau.ac.il/profile/weisss",
     "sha256": "352c133b683dc28e498da32d6ed6ab8118bf226475c516bb201b2123282b3b02",
     "observed": "2026-12-03T19:02:31",
     "quote": "Prof. Shlomo Weiss | Tel Aviv University Top menu Main menu Main Content Strategy Libraries Staff List \u05e2\u05d1\u05e8\u05d9\u05ea \u0639\u0631\u0628\u064a \u4e2d\u6587\u7f51 \u0420\u0443\u0441\u0441\u043a\u0438\u0439 Inquiry Portal Student Portal Registration Search This site Global search About Our Story Strategy Newsroom International Ranking History TAU Review Magazine Prizes and Honors Message from the President Sustainability Organization Departments and Administrative Offices Office of the President Office of the Rector TAU Leadership Academic Sec",
     "match": "Shlomo Weiss",
     "offset": 6
    },
    {
     "url": "https://english.tau.ac.il/profile/weisss",
     "sha256": "352c133b683dc28e498da32d6ed6ab8118bf226475c516bb201b2123282b3b02",
     "observed": "2026-12-03T19:02:31",
     "quote": "arch Partners Joint Teaching & Degrees Mobility Programs Customized & Faculty-Led Programs Current Joint Funding Opportunities You are here Homepage of Tel Aviv University > Prof. Shlomo Weiss Prof. Shlomo Weiss Retired in School of Electrical Engineering Email: weiss@eng.tau.ac.il Phone: 03-6407400 My CRIS profile: My CRIS profile Website: Website Office: Electrical Engineering, 143 Quick navigation: Hebrew \u05d1\u05d9\u05d4\"\u05e1 \u05dc\u05d4\u05e0\u05d3\u05e1\u05ea \u05d7\u05e9\u05de\u05dc \u05d1\u05d3\u05d9\u05de\u05d5\u05e1 About TAU Academic Units Campus Map Transport & Parking Emergency Contacts Phone Directory Dean of Students Sexual Harassment Prevention Student Union Computer Services Academic Calendar Libraries Accessib",
     "match": "Shlomo Weiss",
     "offset": 3274
    },
    {
     "url": "https://english.tau.ac.il/profile/weisss",
     "sha256": "352c133b683dc28e498da32d6ed6ab8118bf226475c516bb201b2123282b3b02",
     "observed": "2026-12-03T19:02:31",
     "quote": " attribute: Search HTML title attribute: Discover TAU Shop HTML aria-label attribute: breadcrumbs HTML title attribute: Homepage of Tel Aviv University HTML title attribute: Prof. Shlomo Weiss HTML alt attribute: Prof. Shlomo Weiss HTML title attribute: Prof. Shlomo Weiss HTML alt attribute: Prof. Shlomo Weiss HTML alt attribute: Tel Aviv University Logo",
     "match": "Shlomo Weiss",
     "offset": 4967
    }
   ]
  },
  {
   "name": "Simon Mauras",
   "source_id": "https://dblp.org/pid/199/6302",
   "frozen_fingerprint": "7632900ca95deee6",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Sven K\u00f6hler",
   "source_id": "https://dblp.org/pid/45/329-1",
   "frozen_fingerprint": "e804d7b92cba6e10",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Tali Dekel",
   "source_id": "https://dblp.org/pid/23/8653",
   "frozen_fingerprint": "e155ef8258ffd018",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Tomasz Ponitka",
   "source_id": "https://openalex.org/A5078514500",
   "frozen_fingerprint": "01869cb1c21dd28a",
   "verdict": "pass",
   "fixed": false,
   "evidence": "The retained unit page is explicitly a research-student directory and names Ponitka Tomasz. No sampled-identifier ownership or eligible faculty/own-PI appointment follows from that student mention. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en.cs.tau.ac.il/computer/research_students",
     "sha256": "2fd11fb0f0ec4e3dab54fa86968ef1378fab6c1df4aa892724c3266552aa116b",
     "observed": "2026-12-03T18:51:21",
     "quote": "cation: | | Pellow David Research Field: Methods for Efficient Assembly of Large Sequencing Experiments Advisor: Prof. Ron Shamir Location: Schreiber, 011 basement | 03-640-5394 | Ponitka Tomasz Raab Sigal Research Field: TBD Advisor: Dani Cohen-Or Location: | \u200b | \u200b Ram Ori Research Field: TBD Advisor: Prof. Amir Globerson Location: Check Point 456 | | Razin Noam Research field:TBD Advisor: Dr. Nadav Cohen Location: | | Rubin Ohad Research Field: Retrieval Augmented Language Models Advisor: Prof. Jonathan Berant Location: Checkpoint 261 \u200b\u200b Rosenberg Aviv Research Field: TBD Advisor: Prof. Yishay Mansour Location: Check Point 464 | | Rot",
     "match": "Ponitka Tomasz",
     "offset": 5492
    }
   ]
  },
  {
   "name": "Tomer Wolfson",
   "source_id": "https://dblp.org/pid/225/5206",
   "frozen_fingerprint": "2ae638a430191038",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Actual provider-owned homepage states current Penn postdoctoral research fellow, previously TAU PhD; the retained TAU research-student page corroborates the student role, not faculty. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en.cs.tau.ac.il/computer/research_students",
     "sha256": "2fd11fb0f0ec4e3dab54fa86968ef1378fab6c1df4aa892724c3266552aa116b",
     "observed": "2026-12-03T18:51:21",
     "quote": " alt attribute: Email HTML alt attribute: Email HTML alt attribute: David Trabish HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Tomer Wolfson HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Phone HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Email HTML alt attribute: Phone HTML al",
     "match": "Tomer Wolfson",
     "offset": 15851
    },
    {
     "url": "https://en.cs.tau.ac.il/computer/research_students",
     "sha256": "2fd11fb0f0ec4e3dab54fa86968ef1378fab6c1df4aa892724c3266552aa116b",
     "observed": "2026-12-03T18:51:21",
     "quote": "vid Research Field: Scaling Symbolic Execution Using On-Demand Analysis Advisor: Dr. Noam Rinetzky Location: | \u200b | Vinker Yael Advisors: Prof. Daniel Cohen-Or and Dr. Amit Bermano Wolfson Tomer Research Field: TBD Advisor: Prof. Daniel Deutch and Dr. Jonathan Berant Location: | | Yoran Ronnen Ori Research Field: Natural Language processing Advisor: Prof. Jonathan Berant Location: Checkpoint 261 | Tevet Guy Advisors: Dr. Amit H. Bermano Location: | Schreiber 321 | Razmadz Kathy Advisors: Prof. Tova Milo Location: | Schreiber, 314 | Cherny-Shahar Tsvi Advisors: Prof. Amiram Yehudai Location: | Honovic Or Advisors: Dr. Omer Levy Location:",
     "match": "Wolfson Tomer",
     "offset": 7138
    }
   ]
  },
  {
   "name": "Uri Shaham",
   "source_id": "https://dblp.org/pid/53/5153-2",
   "frozen_fingerprint": "957b22a4963d4769",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Uri Yechiali",
   "source_id": "https://dblp.org/pid/47/6068",
   "frozen_fingerprint": "488a9f3b63303971",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Current roster/CRIS explicitly say Full Professor(Emeritus). Mathematical publications and former Professor title do not establish independently timed own-PI eligibility. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://en-exact-sciences.tau.ac.il/math/our-researchers",
     "sha256": "d65d35900fe54a932f16b37606699a5500ca06af64aba4987909db648e8b2dc9",
     "observed": "2026-12-03T11:54:22",
     "quote": "itus Prof. Mikhail Sodin Emeritus Prof. David Soudry Emeritus Prof. David Steinberg Emeritus Prof. Arie Tamir Emeritus Prof. Marc Teboulle Emeritus Prof. Eli Turkel Emeritus Prof. Uri[Uri] Yechiali Emeritus Faculty of Exact Sciences About the Faculty Message from the Dean Chairs Institutes, Endowments & Prizes Awards & Prizes Rector's List & Dean's List In Memoriam Events & Conferences News Contact and Visitor Information Staff & Administration Faculty Council Faculty Committees Faculty Administration & Student Secretariat Excellence in Teaching Research School of Chemistry School of Computer Science and AI School of Mathematical Science S",
     "match": "Uri[Uri] Yechiali",
     "offset": 4980
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/uri-yechiali/",
     "sha256": "766a5cfbc83f81ad81dfda6902e9a28f10f417ab40ee7507524bab30441a22e9",
     "observed": "2026-12-03T22:38:30",
     "quote": "Uri Yechiali - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Uri Yechiali Professor Full Professor (Emeritus) , Faculty of Exact Sciences , School of Mathematical Sciences Former affiliatio",
     "match": "Uri Yechiali",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/uri-yechiali/",
     "sha256": "766a5cfbc83f81ad81dfda6902e9a28f10f417ab40ee7507524bab30441a22e9",
     "observed": "2026-12-03T22:38:30",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Uri Yechiali Professor Full Professor (Emeritus) , Faculty of Exact Sciences , School of Mathematical Sciences Former affiliation Full Professor , Faculty of Exact Sciences , School of Mathematical Sciences 1971 \u2026 2026 Research activity per year Overview Fingerprint Network Research output (150) Similar Profiles (1) Fingerprint Dive into the research topics where Uri Yechiali is active. These topic labels come from the works of this person. Together they for",
     "match": "Uri Yechiali",
     "offset": 334
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/uri-yechiali/",
     "sha256": "766a5cfbc83f81ad81dfda6902e9a28f10f417ab40ee7507524bab30441a22e9",
     "observed": "2026-12-03T22:38:30",
     "quote": "athematical Sciences 1971 \u2026 2026 Research activity per year Overview Fingerprint Network Research output (150) Similar Profiles (1) Fingerprint Dive into the research topics where Uri Yechiali is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Single Server Mathematics 100% Performance Measure Mathematics 94% Polling System Keyphrases 85% Probability Generating Function Mathematics 80% Sojourn Time Mathematics 77% Queueing System Mathematics 64% Queue Size Mathematics 62% Performance Measures Keyphrases 61% View full fingerprint Collaborations and top research ",
     "match": "Uri Yechiali",
     "offset": 700
    }
   ]
  },
  {
   "name": "Vladlen Koltun",
   "source_id": "https://dblp.org/pid/66/5458",
   "frozen_fingerprint": "b2e01816b7040cd6",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Actual provider-owned primary describes current Apple and prior Intel research organization leadership. The retained historical TAU affiliation is not extended into an ordinary TAU appointment in2016\u20132026. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "http://vladlen.info/",
     "sha256": "8324129b4bb8a4c6cfd02a80c3c4066a0fdf92b474350af85aaeea8a2b08834c",
     "observed": "2026-12-03T22:24:04",
     "quote": "Home - Vladlen Koltun Home / News / Projects / Publications / Lab / Teaching / Contact / I direct an international research organization at Apple. We are hiring. Email me with your CV if interested. Prior to Apple, I was the Chief Scientist for Intelligent Systems at Intel, where I built an international research lab, based on four continents, that produced high-impact results in robotics, computer vision, image synthesis, machine learning, and other areas. I have me",
     "match": "Vladlen Koltun",
     "offset": 7
    },
    {
     "url": "http://vladlen.info/",
     "sha256": "8324129b4bb8a4c6cfd02a80c3c4066a0fdf92b474350af85aaeea8a2b08834c",
     "observed": "2026-12-03T22:24:04",
     "quote": "blished in Science Robotics and featured on the cover Home / News / Projects / Publications / Lab / Teaching / Contact / COPYRIGHT 2026. ALL RIGHTS RESERVED. HTML title attribute: Vladlen Koltun \u00bb Feed HTML title attribute: Vladlen Koltun \u00bb Comments Feed HTML title attribute: Vladlen Koltun \u00bb Home Comments Feed HTML title attribute: RSD HTML title attribute: Vladlen Koltun HTML alt attribute: Vladlen Koltun HTML title attribute: Vladlen Koltun HTML alt attribute: Vladlen Koltun HTML title attribute: SHARP synthesizes a photorealistic 3D representation from a single photograph in less than a second. The synthesized representation support",
     "match": "Vladlen Koltun",
     "offset": 4291
    },
    {
     "url": "http://vladlen.info/",
     "sha256": "8324129b4bb8a4c6cfd02a80c3c4066a0fdf92b474350af85aaeea8a2b08834c",
     "observed": "2026-12-03T22:24:04",
     "quote": "ladlen Koltun \u00bb Feed HTML title attribute: Vladlen Koltun \u00bb Comments Feed HTML title attribute: Vladlen Koltun \u00bb Home Comments Feed HTML title attribute: RSD HTML title attribute: Vladlen Koltun HTML alt attribute: Vladlen Koltun HTML title attribute: Vladlen Koltun HTML alt attribute: Vladlen Koltun HTML title attribute: SHARP synthesizes a photorealistic 3D representation from a single photograph in less than a second. The synthesized representation supports high-resolution rendering of nearby views, with sharp details and fine structures, at more than 100 frames per second on a standard GPU. (From \"<a href=\"https://vladlen.info/publi",
     "match": "Vladlen Koltun",
     "offset": 4472
    }
   ]
  },
  {
   "name": "Yael Amsterdamer",
   "source_id": "https://dblp.org/pid/88/9060",
   "frozen_fingerprint": "55cd91c280d6c503",
   "verdict": "pass",
   "fixed": false,
   "evidence": "Independently read the exact source record, aliases, original authorship/provider data and bounded saved primary contexts. These records do not establish a source-owned eligible ordinary faculty appointment or independent nonladder own-PI basis for this exact actor in2016\u20132026. Keep unresolved; source unavailability, partial directory coverage and missing name matches are not faculty-absence evidence. No identifier is transferred by name or initials. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": []
  },
  {
   "name": "Yuval Bistritz",
   "source_id": "https://openalex.org/A5044823162",
   "frozen_fingerprint": "0fbe968429287b4a",
   "verdict": "pass",
   "fixed": false,
   "evidence": "CRIS owns the exact author ORCID and explicitly says Full Professor(Emeritus), with former Professor titles undated. Identity and publication activity alone do not establish a nonladder own-PI basis. Exact source identity/fingerprint and retained URL/SHA observations independently read; original context receipt /n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/tau/tau-contexts.json SHAbdd62973b5c444397f6e695167fe929c3ff58d50325160640cea07ded9c933a1.",
   "actual_original_contexts": [
    {
     "url": "https://cris.tau.ac.il/en/persons/yuval-bistritz/",
     "sha256": "b109764ad18efbbdb3707eb48975855aeaa27d19e3251f05c6a94bbfabdfd4d6",
     "observed": "2026-12-03T22:16:47",
     "quote": "Yuval Bistritz - Tel Aviv University Skip to main navigation Skip to search Skip to main content Tel Aviv University Home Update Request & User Guide (TAU staff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Yuval Bistritz Professor Full Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering Former affiliatio",
     "match": "Yuval Bistritz",
     "offset": 0
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/yuval-bistritz/",
     "sha256": "b109764ad18efbbdb3707eb48975855aeaa27d19e3251f05c6a94bbfabdfd4d6",
     "observed": "2026-12-03T22:16:47",
     "quote": "taff only) !!Link opens in a new tab !!Search content at Tel Aviv University Home Experts Research units Research output Datasets Prizes Activities Press/Media View Scopus Profile Yuval Bistritz Professor Full Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering Former affiliations Full Professor , Faculty of Engineering , School of Electrical Engineering Full Professor , Faculty of Engineering , Department of Electrical Engineering - Systems Associate Professor , Faculty of Engineering , Department of Electrical Engineering - Systems Associate Professor , Faculty of Engineering , Engineering General https://",
     "match": "Yuval Bistritz",
     "offset": 336
    },
    {
     "url": "https://cris.tau.ac.il/en/persons/yuval-bistritz/",
     "sha256": "b109764ad18efbbdb3707eb48975855aeaa27d19e3251f05c6a94bbfabdfd4d6",
     "observed": "2026-12-03T22:16:47",
     "quote": "-0120-4219 1978 \u2026 2026 Research activity per year Overview Fingerprint Network Research output (94) Prizes (1) Similar Profiles (1) Fingerprint Dive into the research topics where Yuval Bistritz is active. These topic labels come from the works of this person. Together they form a unique fingerprint. 1 Similar Profiles Polynomial Mathematics 100% Stability Test Keyphrases 52% Unit Circle Keyphrases 44% Immittance Keyphrases 32% Location of Zeros Keyphrases 28% Two Dimensional Keyphrases 27% Integer Mathematics 24% Matrix (Mathematics) Mathematics 22% View full fingerprint Collaborations and top research areas from the last five years Re",
     "match": "Yuval Bistritz",
     "offset": 999
    }
   ]
  }
 ],
 "reviewed_at": "2026-12-04T06:35:02Z",
 "independent_review_receipt": {
  "path": "/n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/tau-r4-independent/review-receipt.json",
  "sha256": "d76a167428c78ebef867faf3bd9898f1731ba3e1c4c2bea6f6d644654e7aa670"
 },
 "independent_native_fix_receipt": {
  "path": "/n/fs/resemble/homogenizing-science/scratch/cohort-stage2-1203/review-remaining-final/tau-r5/INDEPENDENT-FIXCHECK.json",
  "sha256": "f1f386526707413bd1b72c7100aff32d0fd66491476396aca0fe5e0d1323c983"
 }
}
```

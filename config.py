import os
current_directory = os.getcwd()
LOGS_DIRECTORY = os.path.join(current_directory, 'logs')

STATE_CODES_URL = "https://egramswaraj.gov.in/webservice/getStateWisePlanCount"
DISTRICT_CODES_URL = "https://egramswaraj.gov.in/webservice/getZPWisePlanCount"
BLOCK_CODES_URL = "https://egramswaraj.gov.in/webservice/getBPWisePlanCount"
PANCHAYAT_CODES_URL = "https://egramswaraj.gov.in/webservice/getGPWisePlanCount"
PLAN_CODES_URL = "https://egramswaraj.gov.in/approveActionPlanData.do"
CHILD_INDICATORS_URL = "https://egramswaraj.gov.in/approveactionforgpdp.do"


CHILD_INDICATORS = ['Construction of Child Friendly toilets with urinal for Boys and Girls',
       'Construction/ Upgradation/ Maintenance of Child Friendly toilets with urinal for Boys and Girls',
       'VPRP : Public Goods-Compound Wall for Government Schools',
       'VPRP: Public Goods- School furniture (Desk bench , black boards)',
       'Maintenance of school buildings',
       'VPRP: Public Goods- School furniture (Desk bench black boards)',
       'Piped drinking water to public institutions/markets/mela grounds/public health centre/residential schools/playground',
       'VPRP: SDP - Child Marriage (Women and Child Development)',
       'VPRP: Demand for child welfare under state scheme',
       'VPRP SDP: Violence against women and children (Women and Child Development)',
       'VPRP: SDP - Child Labour',
       'Nukkad Natak on maternal and Child health',
       "VPRP: Demand for child welfare under state scheme",
       'VPRP SDP: Human Trafficking (Women and Child Development',
       'PRP SDP: Violence against women and children (Women and Child Development)',
       'Awareness Program/ Rallies / Street Play on child marriage child labour, child marriage, trafficking',
       'Awareness camp on different schemes related to special children',
       'Construction of Child Friendly Corner in AWC/ School/ GP/ Public Building',
       'VPRP- Public Services- Uniform in Schools',
       'VPRP Demand for Distribution of assistive devices to the special need children under state scheme',
       'Wall Paintings for awareness on PMJAY Scheme/ child healt',
       'Construction of Ramp in AWC/ School for special need children',
       'VPRP: SDP - School Drop Outs',
       'VPRP- Public Services- Take Home Ration in School',
       'Construction / Maintenance of Separate toilets for girls and boys in schools',
       'Installation of RO unit for drinking water in AWC/ Schools',
       'Awareness Camp/street play on Prevention of Early Marriage for institutional/nutritional requirement & access to ANC & PNC/child health/immunisation',
       "Construction of Child Friendly toilets with urinal for Boys and Girls'",
       '\nVPRP SDP: Human Trafficking (Women and Child Development',
       'Wall Paintings for awareness on PMJAY Scheme/ child health']
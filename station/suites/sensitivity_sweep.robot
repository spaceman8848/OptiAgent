*** Settings ***
Documentation    Sensitivity Sweep Test Suite.
...              Sweeps input power from -3 dBm to sensitivity limit, measuring BER at each point.
Resource         resources/common_keywords.robot
Suite Setup      Setup Test Environment    ${MODULE_TYPE}
Suite Teardown   Teardown Test Environment
Test Timeout     1 hour

*** Variables ***
${MODULE_TYPE}        SFP28-100G-SR
${START_POWER_DBM}    -3.0
${STEP_DBM}           1.0
${MIN_POWER_DBM}      -18.0
${BER_THRESHOLD}      5e-5

*** Test Cases ***
Module Info Read
    [Documentation]    Read module info before test
    [Tags]    setup    module_info
    ${result}=    Run Skill And Check    module_info_read
    Log    Module: ${result['extra']['vendor_name']} ${result['extra']['vendor_pn']}    INFO

Sensitivity Measurement
    [Documentation]    Perform sensitivity sweep from ${START_POWER_DBM} dBm to sensitivity limit
    [Tags]    sensitivity    optical
    Log    Starting sensitivity sweep from ${START_POWER_DBM} dBm, BER threshold = ${BER_THRESHOLD}    INFO
    ${params}=    Create Dictionary
    ...    module_type=${MODULE_TYPE}
    ...    ber_threshold=${BER_THRESHOLD}
    ...    start_power_dbm=${START_POWER_DBM}
    ...    step_dbm=${STEP_DBM}
    ...    min_power_dbm=${MIN_POWER_DBM}
    ${result}=    SkillLib.Run Skill    sensitivity_test    ${params}
    Log Test Result    Sensitivity    ${result}
    ${sensitivity}=    Get From Dictionary    ${result}    value
    Log    Measured sensitivity: ${sensitivity} dBm    INFO
    Should Be Equal    ${result['status']}    PASS    msg=Sensitivity test failed: ${result.get('message','')}

DDM After Sensitivity Test
    [Documentation]    Capture DDM state after sensitivity sweep
    [Tags]    ddm    diagnostic
    ${ddm}=    Run Skill And Check    ddm_read
    Log    Post-sweep DDM: ${ddm['message']}    INFO

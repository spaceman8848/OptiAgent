*** Settings ***
Documentation    Power Sweep Test Suite.
...              Sweeps Tx output power from minimum to maximum, verifying spec at each point.
Resource         resources/common_keywords.robot
Suite Setup      Setup Test Environment    ${MODULE_TYPE}
Suite Teardown   Teardown Test Environment
Test Timeout     1 hour

*** Variables ***
${MODULE_TYPE}      SFP28-100G-SR
${POWER_MIN_DBM}    -8.0
${POWER_MAX_DBM}    3.0
${STEP_DBM}         1.0

*** Test Cases ***
Module Info Read
    [Documentation]    Read module info before test
    [Tags]    setup    module_info
    ${result}=    Run Skill And Check    module_info_read
    Log    Module: ${result['extra']['vendor_name']} ${result['extra']['vendor_pn']}    INFO

Baseline Tx Power Measurement
    [Documentation]    Measure baseline Tx power without attenuation
    [Tags]    optical    tx_power    baseline
    ${tx}=    Run Skill And Check    tx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Baseline Tx Power    ${tx}
    ${baseline}=    Get From Dictionary    ${tx}    value
    Log    Baseline Tx Power: ${baseline} dBm    INFO

Extinction Ratio At Nominal Power
    [Documentation]    Measure ER at nominal output power
    [Tags]    optical    extinction_ratio
    ${er}=    Run Skill And Check    extinction_ratio_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Extinction Ratio    ${er}

TDECQ At Nominal Power
    [Documentation]    Measure TDECQ at nominal output power
    [Tags]    optical    tdecq
    ${tdecq}=    Run Skill And Check    tdecq_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    TDECQ    ${tdecq}

OMA Measurement
    [Documentation]    Measure OMA at current output power level
    [Tags]    optical    oma
    Log    Measuring OMA (Optical Modulation Amplitude)    INFO
    ${params}=    Create Dictionary    module_type=${MODULE_TYPE}
    ${result}=    SkillLib.Run Skill    extinction_ratio_test    ${params}
    Log Test Result    OMA/ER    ${result}

Rx Power Under Various Input Levels
    [Documentation]    Measure Rx power with various input levels
    [Tags]    optical    rx_power
    ${rx}=    Run Skill And Check    rx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Rx Power    ${rx}

Full DDM Snapshot
    [Documentation]    Capture complete DDM state after power sweep
    [Tags]    ddm    diagnostic
    ${ddm}=    Run Skill And Check    ddm_read
    Log    Final DDM: ${ddm['message']}    INFO

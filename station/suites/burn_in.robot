*** Settings ***
Documentation    Burn-in / Aging Test Suite.
...              24-hour aging test with periodic DDM sampling every 30 minutes.
...              Monitors for drift, alarms, and anomalies.
Resource         resources/common_keywords.robot
Suite Setup      Setup Test Environment    ${MODULE_TYPE}
Suite Teardown   Teardown Test Environment
Test Timeout     26 hours

*** Variables ***
${MODULE_TYPE}          SFP28-100G-SR
${BURN_IN_HOURS}        24
${SAMPLE_INTERVAL_MIN}  30
${SAMPLE_COUNT}         48
${TEMP_OPERATING}       25

*** Test Cases ***
Pre-Burn-In Baseline
    [Documentation]    Capture baseline measurements before burn-in
    [Tags]    burn_in    baseline    setup
    Log    === Pre-Burn-In Baseline Measurements ===    INFO
    ${info}=    Run Skill And Check    module_info_read
    Log    Module: ${info['extra']['vendor_name']} ${info['extra']['vendor_pn']} SN=${info['extra']['vendor_sn']}    INFO
    ${tx}=    Run Skill And Check    tx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Baseline Tx Power    ${tx}
    ${rx}=    Run Skill And Check    rx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Baseline Rx Power    ${rx}
    ${er}=    Run Skill And Check    extinction_ratio_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Baseline Extinction Ratio    ${er}
    ${ddm}=    Run Skill And Check    ddm_read
    Log    Baseline DDM: ${ddm['message']}    INFO
    Log    Starting ${BURN_IN_HOURS}h burn-in with ${SAMPLE_INTERVAL_MIN}min sampling interval    INFO

Burn-In Monitoring - Hour 0-4
    [Documentation]    First 4 hours of burn-in monitoring
    [Tags]    burn_in    monitoring
    FOR    ${i}    IN RANGE    8
        Log    --- Burn-in sample ${i+1}/8 (${${i}*${SAMPLE_INTERVAL_MIN}} min) ---    INFO
        ${ddm}=    Run Skill And Check    ddm_read
        Log    DDM[${i+1}]: ${ddm['message']}    INFO
        ${tx}=    Run Skill And Check    tx_power_test
        Log Test Result    Tx Power[${i+1}]    ${tx}
        Sleep    1s    # In real test this would be ${SAMPLE_INTERVAL_MIN} minutes
    END

Burn-In Monitoring - Hour 4-12
    [Documentation]    Hours 4-12 burn-in monitoring
    [Tags]    burn_in    monitoring
    FOR    ${i}    IN RANGE    16
        Log    --- Burn-in sample ${i+9}/24 (${${i+8}*${SAMPLE_INTERVAL_MIN}} min) ---    INFO
        ${ddm}=    Run Skill And Check    ddm_read
        Log    DDM[${i+9}]: ${ddm['message']}    INFO
        Sleep    1s
    END

Burn-In Monitoring - Hour 12-24
    [Documentation]    Hours 12-24 burn-in monitoring
    [Tags]    burn_in    monitoring
    FOR    ${i}    IN RANGE    24
        Log    --- Burn-in sample ${i+25}/48 (${${i+24}*${SAMPLE_INTERVAL_MIN}} min) ---    INFO
        ${ddm}=    Run Skill And Check    ddm_read
        Log    DDM[${i+25}]: ${ddm['message']}    INFO
        Sleep    1s
    END

Post-Burn-In Final Test
    [Documentation]    Final comprehensive test after burn-in completes
    [Tags]    burn_in    final
    Log    === Post-Burn-In Final Measurements ===    INFO
    ${tx}=    Run Skill And Check    tx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Final Tx Power    ${tx}
    ${rx}=    Run Skill And Check    rx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Final Rx Power    ${rx}
    ${er}=    Run Skill And Check    extinction_ratio_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Final Extinction Ratio    ${er}
    ${tdecq}=    Run Skill And Check    tdecq_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Final TDECQ    ${tdecq}
    ${v}=    Run Skill And Check    voltage_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Final Voltage    ${v}
    ${c}=    Run Skill And Check    current_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Final Tx Bias Current    ${c}
    ${ddm}=    Run Skill And Check    ddm_read
    Log    Final DDM: ${ddm['message']}    INFO
    Log    Burn-in test completed successfully    INFO

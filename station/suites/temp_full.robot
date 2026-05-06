*** Settings ***
Documentation    Full Temperature Test Suite — Optical + Electrical parameters at multiple temperatures.
...              Tests all parameters at -5°C, 25°C, and 85°C.
Resource         resources/common_keywords.robot
Suite Setup      Setup Test Environment    ${MODULE_TYPE}
Suite Teardown   Teardown Test Environment
Test Timeout     4 hours

*** Variables ***
${MODULE_TYPE}      SFP28-100G-SR
${TEMP_LOW}         -5
${TEMP_ROOM}        25
${TEMP_HIGH}        85
${TEMP_TOLERANCE}   2.0
${STABILIZE_MIN}    15
${STABILIZE_S}      60

*** Test Cases ***
Module Info And DDM Baseline
    [Documentation]    Capture module info and baseline DDM at room temperature
    [Tags]    setup    module_info    baseline
    ${info}=    Run Skill And Check    module_info_read
    Log    Module: ${info['extra']['vendor_name']} ${info['extra']['vendor_pn']} SN=${info['extra']['vendor_sn']}    INFO
    ${ddm}=    Run Skill And Check    ddm_read
    Log    Baseline DDM: ${ddm['message']}    INFO

Low Temperature Full Test (-5°C)
    [Documentation]    Full test at low temperature -5°C
    [Tags]    temperature    full    low_temp
    Set Temperature And Wait    ${TEMP_LOW}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    === Full test at ${TEMP_LOW}°C ===    INFO
    # Optical
    ${tx}=    Run Skill And Check    tx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Power @ ${TEMP_LOW}°C    ${tx}
    ${rx}=    Run Skill And Check    rx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Rx Power @ ${TEMP_LOW}°C    ${rx}
    ${er}=    Run Skill And Check    extinction_ratio_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Extinction Ratio @ ${TEMP_LOW}°C    ${er}
    # Electrical
    ${v}=    Run Skill And Check    voltage_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Voltage @ ${TEMP_LOW}°C    ${v}
    ${c}=    Run Skill And Check    current_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Bias Current @ ${TEMP_LOW}°C    ${c}
    ${p}=    Run Skill And Check    power_consumption_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Power Consumption @ ${TEMP_LOW}°C    ${p}
    # DDM snapshot
    ${ddm}=    Run Skill And Check    ddm_read
    Log    DDM @ ${TEMP_LOW}°C: ${ddm['message']}    INFO

Room Temperature Full Test (25°C)
    [Documentation]    Full test at room temperature 25°C, including TDECQ and eye diagram
    [Tags]    temperature    full    room_temp
    Set Temperature And Wait    ${TEMP_ROOM}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    === Full test at ${TEMP_ROOM}°C ===    INFO
    # Optical
    ${tx}=    Run Skill And Check    tx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Power @ ${TEMP_ROOM}°C    ${tx}
    ${rx}=    Run Skill And Check    rx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Rx Power @ ${TEMP_ROOM}°C    ${rx}
    ${er}=    Run Skill And Check    extinction_ratio_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Extinction Ratio @ ${TEMP_ROOM}°C    ${er}
    ${tdecq}=    Run Skill And Check    tdecq_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    TDECQ @ ${TEMP_ROOM}°C    ${tdecq}
    ${eye}=    Run Skill And Check    eye_diagram_test
    Log Test Result    Eye Diagram @ ${TEMP_ROOM}°C    ${eye}
    # Electrical
    ${v}=    Run Skill And Check    voltage_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Voltage @ ${TEMP_ROOM}°C    ${v}
    ${c}=    Run Skill And Check    current_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Bias Current @ ${TEMP_ROOM}°C    ${c}
    ${p}=    Run Skill And Check    power_consumption_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Power Consumption @ ${TEMP_ROOM}°C    ${p}
    # Sensitivity
    ${sens}=    Run Skill And Check    sensitivity_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Sensitivity @ ${TEMP_ROOM}°C    ${sens}

High Temperature Full Test (85°C)
    [Documentation]    Full test at high temperature 85°C
    [Tags]    temperature    full    high_temp
    Set Temperature And Wait    ${TEMP_HIGH}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    === Full test at ${TEMP_HIGH}°C ===    INFO
    # Optical
    ${tx}=    Run Skill And Check    tx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Power @ ${TEMP_HIGH}°C    ${tx}
    ${rx}=    Run Skill And Check    rx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Rx Power @ ${TEMP_HIGH}°C    ${rx}
    ${er}=    Run Skill And Check    extinction_ratio_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Extinction Ratio @ ${TEMP_HIGH}°C    ${er}
    # Electrical
    ${v}=    Run Skill And Check    voltage_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Voltage @ ${TEMP_HIGH}°C    ${v}
    ${c}=    Run Skill And Check    current_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Bias Current @ ${TEMP_HIGH}°C    ${c}
    ${p}=    Run Skill And Check    power_consumption_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Power Consumption @ ${TEMP_HIGH}°C    ${p}
    # DDM snapshot
    ${ddm}=    Run Skill And Check    ddm_read
    Log    DDM @ ${TEMP_HIGH}°C: ${ddm['message']}    INFO

Return To Room Temperature
    [Documentation]    Return chamber to room temperature after full test
    [Tags]    cleanup    temperature
    Set Temperature And Wait    ${TEMP_ROOM}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    Full temperature test completed, chamber at room temperature    INFO

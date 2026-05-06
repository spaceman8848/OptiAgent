*** Settings ***
Documentation    High/Low Temperature Electrical Performance Test Suite.
...              Tests Voltage, Current, and Power Consumption at -5°C, 25°C, and 85°C.
Resource         resources/common_keywords.robot
Suite Setup      Setup Test Environment    ${MODULE_TYPE}
Suite Teardown   Teardown Test Environment
Test Timeout     2 hours

*** Variables ***
${MODULE_TYPE}      SFP28-100G-SR
${TEMP_LOW}         -5
${TEMP_ROOM}        25
${TEMP_HIGH}        85
${TEMP_TOLERANCE}   2.0
${STABILIZE_MIN}    15
${STABILIZE_S}      60

*** Test Cases ***
Module Info Read
    [Documentation]    Read module info before test
    [Tags]    setup    module_info
    ${result}=    Run Skill And Check    module_info_read
    Log    Module: ${result['extra']['vendor_name']} ${result['extra']['vendor_pn']}    INFO

Low Temperature Electrical Test (-5°C)
    [Documentation]    Measure electrical parameters at low temperature -5°C
    [Tags]    temperature    electrical    low_temp
    Set Temperature And Wait    ${TEMP_LOW}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    --- Measuring electrical parameters at ${TEMP_LOW}°C ---    INFO
    ${v}=    Run Skill And Check    voltage_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Voltage @ ${TEMP_LOW}°C    ${v}
    ${c}=    Run Skill And Check    current_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Bias Current @ ${TEMP_LOW}°C    ${c}
    ${p}=    Run Skill And Check    power_consumption_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Power Consumption @ ${TEMP_LOW}°C    ${p}

Room Temperature Electrical Test (25°C)
    [Documentation]    Measure electrical parameters at room temperature 25°C
    [Tags]    temperature    electrical    room_temp
    Set Temperature And Wait    ${TEMP_ROOM}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    --- Measuring electrical parameters at ${TEMP_ROOM}°C ---    INFO
    ${v}=    Run Skill And Check    voltage_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Voltage @ ${TEMP_ROOM}°C    ${v}
    ${c}=    Run Skill And Check    current_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Bias Current @ ${TEMP_ROOM}°C    ${c}
    ${p}=    Run Skill And Check    power_consumption_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Power Consumption @ ${TEMP_ROOM}°C    ${p}
    ${ddm}=    Run Skill And Check    ddm_read
    Log Test Result    DDM @ ${TEMP_ROOM}°C    ${ddm}

High Temperature Electrical Test (85°C)
    [Documentation]    Measure electrical parameters at high temperature 85°C
    [Tags]    temperature    electrical    high_temp
    Set Temperature And Wait    ${TEMP_HIGH}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    --- Measuring electrical parameters at ${TEMP_HIGH}°C ---    INFO
    ${v}=    Run Skill And Check    voltage_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Voltage @ ${TEMP_HIGH}°C    ${v}
    ${c}=    Run Skill And Check    current_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Bias Current @ ${TEMP_HIGH}°C    ${c}
    ${p}=    Run Skill And Check    power_consumption_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Power Consumption @ ${TEMP_HIGH}°C    ${p}

Return To Room Temperature
    [Documentation]    Return chamber to room temperature
    [Tags]    cleanup    temperature
    Set Temperature And Wait    ${TEMP_ROOM}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    Chamber returned to room temperature    INFO

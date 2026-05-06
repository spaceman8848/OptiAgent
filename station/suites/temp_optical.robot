*** Settings ***
Documentation    High/Low Temperature Optical Performance Test Suite.
...              Tests Tx Power, Rx Power, and Extinction Ratio at -5°C, 25°C, and 85°C.
Resource         resources/common_keywords.robot
Suite Setup      Setup Test Environment    ${MODULE_TYPE}
Suite Teardown   Teardown Test Environment
Test Timeout     2 hours

*** Variables ***
${MODULE_TYPE}          SFP28-100G-SR
${TEMP_LOW}             -5
${TEMP_ROOM}            25
${TEMP_HIGH}            85
${TEMP_TOLERANCE}       2.0
${STABILIZE_MIN}        15
${STABILIZE_S}          60

*** Test Cases ***
Module Info Read
    [Documentation]    Read module basic information before temperature test
    [Tags]    setup    module_info
    ${result}=    Run Skill And Check    module_info_read
    Log    Module: ${result['extra']['vendor_name']} ${result['extra']['vendor_pn']}    INFO
    Set Suite Variable    ${MODULE_INFO}    ${result}

Low Temperature Optical Test (-5°C)
    [Documentation]    Measure optical parameters at low temperature -5°C
    [Tags]    temperature    optical    low_temp
    Set Temperature And Wait    ${TEMP_LOW}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    --- Measuring optical parameters at ${TEMP_LOW}°C ---    INFO
    ${tx}=    Run Skill And Check    tx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Power @ ${TEMP_LOW}°C    ${tx}
    ${rx}=    Run Skill And Check    rx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Rx Power @ ${TEMP_LOW}°C    ${rx}
    ${er}=    Run Skill And Check    extinction_ratio_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Extinction Ratio @ ${TEMP_LOW}°C    ${er}

Room Temperature Optical Test (25°C)
    [Documentation]    Measure optical parameters at room temperature 25°C
    [Tags]    temperature    optical    room_temp
    Set Temperature And Wait    ${TEMP_ROOM}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    --- Measuring optical parameters at ${TEMP_ROOM}°C ---    INFO
    ${tx}=    Run Skill And Check    tx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Power @ ${TEMP_ROOM}°C    ${tx}
    ${rx}=    Run Skill And Check    rx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Rx Power @ ${TEMP_ROOM}°C    ${rx}
    ${er}=    Run Skill And Check    extinction_ratio_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Extinction Ratio @ ${TEMP_ROOM}°C    ${er}
    ${tdecq}=    Run Skill And Check    tdecq_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    TDECQ @ ${TEMP_ROOM}°C    ${tdecq}

High Temperature Optical Test (85°C)
    [Documentation]    Measure optical parameters at high temperature 85°C
    [Tags]    temperature    optical    high_temp
    Set Temperature And Wait    ${TEMP_HIGH}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    --- Measuring optical parameters at ${TEMP_HIGH}°C ---    INFO
    ${tx}=    Run Skill And Check    tx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Tx Power @ ${TEMP_HIGH}°C    ${tx}
    ${rx}=    Run Skill And Check    rx_power_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Rx Power @ ${TEMP_HIGH}°C    ${rx}
    ${er}=    Run Skill And Check    extinction_ratio_test    {"module_type": "${MODULE_TYPE}"}
    Log Test Result    Extinction Ratio @ ${TEMP_HIGH}°C    ${er}

Return To Room Temperature
    [Documentation]    Return chamber to room temperature after testing
    [Tags]    cleanup    temperature
    Set Temperature And Wait    ${TEMP_ROOM}    ${TEMP_TOLERANCE}    ${STABILIZE_MIN}    ${STABILIZE_S}
    Log    Chamber returned to room temperature    INFO

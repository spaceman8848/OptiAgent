*** Settings ***
Documentation    Common keywords for OptiAgent test suites.
...              Wraps Python skill execution via SkillLibrary.
Library          Collections
Library          OperatingSystem
Library          String
Library          ${CURDIR}/../../../station/rf_skill_library.py    WITH NAME    SkillLib

*** Variables ***
${DEFAULT_MODULE_TYPE}    SFP28-100G-SR
${LOG_LEVEL}             INFO
${RESULT_DIR}            ${CURDIR}/../../../results

*** Keywords ***
Setup Test Environment
    [Documentation]    Initialize resource manager and skill registry
    [Arguments]    ${module_type}=${DEFAULT_MODULE_TYPE}    ${simulation_mode}=${TRUE}
    SkillLib.Initialize    simulation_mode=${simulation_mode}
    Log    Test environment initialized for module: ${module_type}    ${LOG_LEVEL}

Teardown Test Environment
    [Documentation]    Cleanup resources
    SkillLib.Cleanup
    Log    Test environment cleaned up    ${LOG_LEVEL}

Run Skill And Check
    [Documentation]    Execute a skill and optionally check pass/fail
    [Arguments]    ${skill_name}    ${params}=${None}    ${expect_pass}=${TRUE}
    ${result}=    SkillLib.Run Skill    ${skill_name}    ${params}
    Log    Skill ${skill_name}: ${result['status']} value=${result.get('value')} ${result.get('unit','')}    ${LOG_LEVEL}
    IF    ${expect_pass}
        Should Be Equal    ${result['status']}    PASS    msg=Skill ${skill_name} expected PASS but got ${result['status']}: ${result.get('message','')}
    END
    RETURN    ${result}

Set Temperature And Wait
    [Documentation]    Set temperature setpoint and wait for stable
    [Arguments]    ${temp_c}    ${tolerance}=${2.0}    ${timeout_min}=${30}    ${stable_s}=${60}
    Log    Setting temperature to ${temp_c}°C    ${LOG_LEVEL}
    ${set_result}=    SkillLib.Run Skill    set_temperature    {"setpoint": ${temp_c}}
    Should Be Equal    ${set_result['status']}    PASS    msg=Failed to set temperature
    Log    Waiting for temperature ${temp_c}°C to stabilize (tolerance=±${tolerance}°C)    ${LOG_LEVEL}
    ${wait_result}=    SkillLib.Run Skill    wait_temperature_stable
    ...    {"target_temp": ${temp_c}, "tolerance": ${tolerance}, "timeout_minutes": ${timeout_min}, "stable_duration_s": ${stable_s}}
    Should Be Equal    ${wait_result['status']}    PASS    msg=Temperature did not stabilize at ${temp_c}°C
    Log    Temperature stable at ${wait_result.get('value')}°C    ${LOG_LEVEL}
    RETURN    ${wait_result}

Measure Optical Parameters
    [Documentation]    Measure full optical parameter set at current conditions
    [Arguments]    ${module_type}=${DEFAULT_MODULE_TYPE}
    ${tx}=    Run Skill And Check    tx_power_test    {"module_type": "${module_type}"}
    ${rx}=    Run Skill And Check    rx_power_test    {"module_type": "${module_type}"}
    ${er}=    Run Skill And Check    extinction_ratio_test    {"module_type": "${module_type}"}
    ${results}=    Create Dictionary
    ...    tx_power=${tx}
    ...    rx_power=${rx}
    ...    extinction_ratio=${er}
    RETURN    ${results}

Measure Electrical Parameters
    [Documentation]    Measure full electrical parameter set at current conditions
    [Arguments]    ${module_type}=${DEFAULT_MODULE_TYPE}
    ${voltage}=    Run Skill And Check    voltage_test    {"module_type": "${module_type}"}
    ${current}=    Run Skill And Check    current_test    {"module_type": "${module_type}"}
    ${power}=    Run Skill And Check    power_consumption_test    {"module_type": "${module_type}"}
    ${results}=    Create Dictionary
    ...    voltage=${voltage}
    ...    current=${current}
    ...    power_consumption=${power}
    RETURN    ${results}

Log Test Result
    [Documentation]    Log a skill result in a structured format
    [Arguments]    ${test_name}    ${result}
    ${status}=    Get From Dictionary    ${result}    status    default=UNKNOWN
    ${value}=     Get From Dictionary    ${result}    value      default=N/A
    ${unit}=      Get From Dictionary    ${result}    unit       default=
    ${msg}=       Get From Dictionary    ${result}    message    default=
    Log    [${status}] ${test_name}: ${value} ${unit} | ${msg}    ${LOG_LEVEL}

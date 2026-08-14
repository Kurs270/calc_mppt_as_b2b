"""The victron_mppt component."""

from __future__ import annotations
import homeassistant.helpers.config_validation as cv
import voluptuous as vol

import logging

from homeassistant.config_entries import ConfigEntry

from homeassistant.core import (
    CALLBACK_TYPE,
    HomeAssistant,
    ServiceCall,
    SupportsResponse,
    callback,
)

# import victron_mppt

from time import monotonic

_LOGGER = logging.getLogger(__name__)

MAX_B2B_CURRENT = 7.0
ADJUSTMENT_THRESHOLD = 0.5
ADJUSTMENT_STEP = 0.5


async def async_setup(hass: HomeAssistant, entry) -> bool:
    """Set up Victron MPPT from a config entry."""

    async def async_handle_calc_mppt(call: ServiceCall):
        """Handle the send service call."""

        target_current = 0.0

        try:
            batt_current = float(hass.states.get("sensor.battery_current").state)
            b2b_current_state = hass.states.get("sensor.mppt_b2b_current")
            b2b_current_setpoint_state = hass.states.get(
                "input_number.b2b_current_setpoint"
            )
            old_state = hass.states.get("input_boolean.mppt_b2b").state
            min_cell_voltage_24 = float(hass.states.get("sensor.min_cell_voltage").state)
            min_cell_voltage_12 = float(hass.states.get("sensor.main_batt_min_cell_voltage").state)
            max_cell_voltage_24 = float(hass.states.get("sensor.max_cell_voltage").state)
            max_cell_voltage_12 = float(hass.states.get("sensor.main_batt_max_cell_voltage").state)
        except:
            _LOGGER.warning("entity not existing, falling back to debug entity")
            batt_current = float(hass.states.get("input_number.batterycurrent").state)
            b2b_current_state = hass.states.get("input_number.b2bcurrent")
            b2b_current_setpoint_state = hass.states.get("input_number.b2bcurrent")
            old_state = hass.states.get("input_boolean.mppt_b2b").state
            min_cell_voltage_24 = 3.2
            min_cell_voltage_12 = 3.2
            max_cell_voltage_24 = 3.2
            max_cell_voltage_12 = 3.2
        try:
            # input current * output current / 24 * 12 / efficency
            b2b_current = float(b2b_current_state.state) / 1.9
        except ValueError:
            b2b_current = 0

        # try to balance cell voltages between 24V and 12V batteries
        try:
            if min_cell_voltage_24 > max_cell_voltage_12:
                target_current = -0.5
            elif max_cell_voltage_24 < min_cell_voltage_12:
                target_current = 0.5
        except ValueError:
            target_current = 0


        _LOGGER.info("battery current %f", batt_current)
        _LOGGER.info("b2b current %f", b2b_current)

        try:
            old_current = float(b2b_current_setpoint_state.state)
        except ValueError:
            old_current = 0

        batt_current -= target_current
        if batt_current > ADJUSTMENT_THRESHOLD:
            # battery is being charged, excess solar current avail, so raise b2b current
            b2b_current += batt_current * ADJUSTMENT_STEP
            if b2b_current > MAX_B2B_CURRENT:
                b2b_current = MAX_B2B_CURRENT
        elif batt_current < -ADJUSTMENT_THRESHOLD:
            b2b_current += batt_current * ADJUSTMENT_STEP
            if b2b_current < 0:
                b2b_current = 0

        b2b_current = round(b2b_current, 2)

        if abs(b2b_current - old_current) > ADJUSTMENT_STEP / 4:
            inputAttributesObject = b2b_current_setpoint_state.attributes.copy()
            hass.states.async_set(
                "input_number.b2b_current_setpoint",
                b2b_current * 1.9,
                inputAttributesObject,
            )
            request_state = hass.states.get(
                "input_boolean.mppt_B2B_Anforderung"
            ).state  # prevent race condition
            new_state = "on" if b2b_current > 0 and request_state else "off"
            if new_state != old_state:
                inputAttributesObject = hass.states.get(
                    "input_boolean.mppt_b2b"
                ).attributes.copy()
                hass.states.async_set(
                    "input_boolean.mppt_b2b", new_state, inputAttributesObject
                )

        return {"response": "response"}

    hass.services.async_register(
        "mppt_b2b_ctrl",
        "mppt_b2b_ctrl",
        async_handle_calc_mppt,
        schema={},
        supports_response=SupportsResponse.OPTIONAL,
    )

    return True

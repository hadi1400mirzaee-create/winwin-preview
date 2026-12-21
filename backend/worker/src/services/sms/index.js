/**
 * Provider-neutral SMS boundary for WIN WIN authentication.
 *
 * Authentication code must call only sendSms(); provider-specific HTTP APIs,
 * credentials and response formats belong in a provider adapter module.
 * No adapter is registered until a provider is selected and security-tested.
 */

export class SmsNotConfiguredError extends Error {
  constructor(message = "SMS provider is not configured") {
    super(message);
    this.name = "SmsNotConfiguredError";
    this.code = "SMS_NOT_CONFIGURED";
  }
}

export class SmsDeliveryError extends Error {
  constructor(message = "SMS delivery failed", retryable = true) {
    super(message);
    this.name = "SmsDeliveryError";
    this.code = "SMS_DELIVERY_FAILED";
    this.retryable = retryable;
  }
}

const ALLOWED_TEMPLATES = new Set([
  "auth_registration_otp",
  "auth_password_reset_otp"
]);

// Add a statically imported provider adapter here only after the provider
// has been selected. Adapter contract: send({ env, to, template, variables,
// idempotencyKey }) => { providerMessageId, accepted }.
const PROVIDERS = Object.freeze({});

function validateMessage(message) {
  if (!message || typeof message !== "object") {
    throw new TypeError("SMS message is required");
  }
  if (typeof message.to !== "string" || !/^\+[1-9][0-9]{7,14}$/.test(message.to)) {
    throw new TypeError("SMS destination must be normalized E.164");
  }
  if (!ALLOWED_TEMPLATES.has(message.template)) {
    throw new TypeError("Unsupported SMS template");
  }
  if (!message.variables || typeof message.variables.code !== "string" ||
      !/^[0-9]{6}$/.test(message.variables.code)) {
    throw new TypeError("A six-digit OTP variable is required");
  }
  if (typeof message.idempotencyKey !== "string" ||
      message.idempotencyKey.length < 16 || message.idempotencyKey.length > 128) {
    throw new TypeError("A bounded idempotency key is required");
  }
}

/**
 * Send one authentication message through the configured provider adapter.
 * Never log the input: it contains the OTP and destination phone number.
 */
export async function sendSms(env, message) {
  validateMessage(message);
  const providerName = String(env?.SMS_PROVIDER || "").trim().toLowerCase();
  if (!providerName) throw new SmsNotConfiguredError();

  const adapter = PROVIDERS[providerName];
  if (!adapter || typeof adapter.send !== "function") {
    throw new SmsNotConfiguredError("Configured SMS provider has no installed adapter");
  }

  try {
    const result = await adapter.send({
      env,
      to: message.to,
      template: message.template,
      variables: message.variables,
      idempotencyKey: message.idempotencyKey
    });
    if (!result || result.accepted !== true) {
      throw new SmsDeliveryError("SMS provider did not accept the message", true);
    }
    return {
      accepted: true,
      providerMessageId: typeof result.providerMessageId === "string"
        ? result.providerMessageId.slice(0, 160)
        : null
    };
  } catch (error) {
    if (error instanceof SmsNotConfiguredError || error instanceof SmsDeliveryError) {
      throw error;
    }
    // Do not forward provider response bodies; they may contain credentials,
    // destination details or other sensitive values.
    throw new SmsDeliveryError("SMS provider request failed", true);
  }
}

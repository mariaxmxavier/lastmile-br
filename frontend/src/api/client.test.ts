import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "./client";
import { operationFixtures } from "./fixtures.generated";

const BASE_ENV = "NEXT_PUBLIC_API_BASE_URL";

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

describe("api client mode switch", () => {
  beforeEach(() => {
    delete process.env[BASE_ENV];
  });

  afterEach(() => {
    delete process.env[BASE_ENV];
    vi.unstubAllGlobals();
  });

  it("returns the default fixture and makes no network call when the base URL is unset", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    const me = await api.getMe();

    const fixture = operationFixtures.getMe;
    expect(fixture.defaultExample).not.toBeNull();
    expect(me).toEqual(fixture.examples[fixture.defaultExample as string]);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("fetches the contract path with the bearer token when the base URL is set", async () => {
    process.env[BASE_ENV] = "http://api.test/";
    const body = operationFixtures.getMe.examples.newCourier;
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(200, body));
    vi.stubGlobal("fetch", fetchMock);

    const me = await api.getMe();

    expect(me).toEqual(body);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith(
      "http://api.test/users/v1.0/me",
      expect.objectContaining({
        method: "GET",
        headers: expect.objectContaining({ Authorization: "Bearer demo" }),
      }),
    );
  });

  it("sends query parameters in fetch mode", async () => {
    process.env[BASE_ENV] = "http://api.test";
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(200, operationFixtures.getEarnings.examples.weekAllSources));
    vi.stubGlobal("fetch", fetchMock);

    await api.getEarnings({ period: "WEEK" });

    expect(fetchMock.mock.calls[0][0]).toBe("http://api.test/financial/v1.0/earnings?period=WEEK");
  });

  it("throws ApiError with status, code and message from the shared error body", async () => {
    process.env[BASE_ENV] = "http://api.test";
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse(404, { code: "ROUTE_NOT_FOUND", message: "Rota não encontrada." })),
    );

    const error = await api.acceptRoute("rt-missing").catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404, code: "ROUTE_NOT_FOUND", message: "Rota não encontrada." });
  });

  it("resolves a 204 response to undefined in fetch mode", async () => {
    process.env[BASE_ENV] = "http://api.test";
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 204 })));

    await expect(api.getCurrentRoute()).resolves.toBeUndefined();
  });
});
